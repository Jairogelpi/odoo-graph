from odoo import api, fields, models
from odoo.exceptions import AccessError
from odoo.orm.models import MAGIC_COLUMNS
from odoo.tools import SQL

from . import evidence, storage
from .origins import DATABASE, EPOCH, FIXTURE, MODELS, OPERATION, ORIGIN, TOOL, new_id, span


def managed_fields(record, names):
    return sorted(
        name for name in names
        if (field := record._fields.get(name)) is not None
        and field.store and field.column_type and not field.compute and not field.related
        and not field.company_dependent and not field.translate and name not in MAGIC_COLUMNS
    )


def observe(record, names=()):
    table = SQL.identifier(record._table)
    columns = SQL(", ").join(SQL.identifier(name) for name in names)
    company = SQL.identifier("company_id") if (
        (field := record._fields.get("company_id")) and field.store and field.column_type
    ) else SQL("NULL")
    record.env.cr.execute(SQL(
        "SELECT pg_relation_filenode(%s::regclass)::text, xmin::text, ctid::text, %s%s FROM %s WHERE id = %s",
        record._table, company, SQL(", %s", columns) if names else SQL(), table, record.id,
    ))
    row = record.env.cr.fetchone()
    if row is None:
        return None
    return {"version": list(row[:3]), "company": row[3], "values": dict(zip(names, row[4:]))}


def authorization(record, verb, names):
    tested = record.sudo(False)
    return {
        "model": tested.browse().has_access(verb), "record": tested.has_access(verb) if record else None,
        "fields": all(tested._has_field_access(tested._fields[name], "write") for name in names),
        "elevated": record.env.su,
    }


def capture_scope(record):
    scope = ORIGIN.get()
    if scope and scope["cursor"] is record.env.cr and record._name in MODELS:
        enrolled = scope["policy"].get("targets", {}).get(record._name)
        if isinstance(enrolled, dict):
            return scope, enrolled
    return None, {}


def operation(record, scope, verb, names):
    env = record.env
    env.cr.execute("SELECT pg_current_xact_id()::text")
    transaction = env.cr.fetchone()[0]
    parent = OPERATION.get()
    origin = scope["event"]
    return {
        "id": new_id(), "kind": "attempt", "operation": new_id(), "execution": origin["execution"],
        "parent_operation": parent["id"] if parent else None, "tool": TOOL.get(),
        "family": origin["family"], "epoch": origin["epoch"], "database": origin["database"],
        "company": origin["company"], "write_company": env.company.id,
        "requester": origin["requester"], "execution_actor": origin["execution_actor"],
        "write_actor": env.uid, "write_sudo": env.su, "transaction": transaction,
        "verb": verb, "model": record._name, "records": record.ids, "fields": names,
    }


def write_effect(record, attempt, before, after, names, flush=None):
    company = (after or before)["company"]
    if company != attempt["company"] or company != attempt["write_company"]:
        return
    event = {**attempt, "id": new_id(), "kind": "prepared", "record": record.id, "fields": names,
             "before_version": before["version"] if before else None,
             "after_version": after["version"] if after else None,
             "flush": flush, "record_company": company}
    event.pop("records", None)
    storage.prepare(record.env, event)


class CausalOrm(models.AbstractModel):
    _inherit = "base"

    def _fill_ai_field(self, field, field_prompt=None):
        with span(self.env, "ai_field"):
            return super()._fill_ai_field(field, field_prompt)

    def write(self, vals):
        scope, enrolled = capture_scope(self)
        if not scope:
            return super().write(vals)
        ids = set(self.ids) & set(enrolled.get("ids", []))
        names = managed_fields(self, set(vals) & set(enrolled.get("fields", [])))
        if not ids or not names:
            return super().write(vals)
        records = self.browse(sorted(ids))
        attempt = operation(records, scope, "write", names)
        checks = {record.id: authorization(record, "write", names) for record in records}
        storage.journal(self.env.registry, attempt)
        # Drain an earlier dirty value before attributing changes to this particular operation.
        records.flush_recordset(names)
        before = {record.id: observe(record, names) for record in records}
        parent = OPERATION.get()
        frame = {"id": attempt["operation"], "model": self._name, "record_ids": ids,
                 "names": set(names), "flushes": {}, "nested": set(), "cursor": self.env.cr}
        token = OPERATION.set(frame)
        try:
            result = super().write(vals)
            records.flush_recordset(names)
            for record in records:
                initial = before[record.id]
                final = observe(record, names)
                if not initial or not final or initial["company"] != final["company"]:
                    continue
                changed = [
                    name for name in names
                    if initial["values"][name] != final["values"][name]
                    and len(frame["flushes"].get((record.id, name), ())) == 1
                    and (self._name, record.id, name) not in frame["nested"]
                ]
                if changed:
                    principals = {name: frame["flushes"][record.id, name][0] for name in changed}
                    write_effect(record, {**attempt, "authorization": checks[record.id]},
                                 initial, final, changed, principals)
            storage.journal(self.env.registry, {**attempt, "id": new_id(), "kind": "returned"})
            return result
        except AccessError:
            storage.journal(self.env.registry, {**attempt, "id": new_id(), "kind": "denied"})
            raise
        finally:
            if parent:
                parent["nested"].update((self._name, record_id, name) for record_id in ids for name in names)
                parent["nested"].update(frame["nested"])
            OPERATION.reset(token)

    def _write_multi(self, vals_list):
        frame = OPERATION.get()
        if frame and frame["cursor"] is self.env.cr and frame["model"] == self._name:
            for record_id, vals in zip(self.ids, vals_list):
                if record_id in frame["record_ids"]:
                    for name in frame["names"] & vals.keys():
                        frame["flushes"].setdefault((record_id, name), []).append(
                            {"actor": self.env.uid, "elevated": self.env.su})
        return super()._write_multi(vals_list)

    @api.model_create_multi
    def create(self, vals_list):
        scope, enrolled = capture_scope(self)
        if not (scope and self._name == FIXTURE and enrolled.get("create") is True):
            return super().create(vals_list)
        names = managed_fields(self, enrolled.get("fields", []))
        if not names:
            return super().create(vals_list)
        attempt = operation(self, scope, "create", names)
        storage.journal(self.env.registry, attempt)
        try:
            records = super().create(vals_list)
        except AccessError:
            storage.journal(self.env.registry, {**attempt, "id": new_id(), "kind": "denied"})
            raise
        records.flush_recordset(names)
        for record in records:
            row = observe(record, names)
            if row:
                write_effect(record, attempt, None, row, names)
        storage.journal(self.env.registry, {**attempt, "id": new_id(), "kind": "returned"})
        return records

    def unlink(self):
        scope, enrolled = capture_scope(self)
        if not (scope and self._name == FIXTURE):
            return super().unlink()
        selected = self.browse(sorted(set(self.ids) & set(enrolled.get("ids", []))))
        if not selected:
            return super().unlink()
        # A deletion affects the logical record. The field list defines the minimal visible scope.
        names = managed_fields(self, enrolled.get("fields", []))
        if not names:
            return super().unlink()
        attempt = operation(selected, scope, "unlink", names)
        storage.journal(self.env.registry, attempt)
        before = {record.id: observe(record) for record in selected}
        try:
            result = super().unlink()
        except AccessError:
            storage.journal(self.env.registry, {**attempt, "id": new_id(), "kind": "denied"})
            raise
        for record in selected:
            if before[record.id] and observe(record) is None:
                write_effect(record, attempt, before[record.id], None, names)
        storage.journal(self.env.registry, {**attempt, "id": new_id(), "kind": "returned"})
        return result


class Fixture(models.Model):
    _name = FIXTURE
    _description = "Synthetic causal capture fixture"

    name = fields.Char(required=True)
    note = fields.Char()
    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company)
    related_fixture_id = fields.Many2one(FIXTURE)
    computed_note = fields.Char(compute="_compute_note", store=True)

    @api.depends("note")
    def _compute_note(self):
        for record in self:
            record.computed_note = record.note and record.note.upper()


class CausalStore(models.AbstractModel):
    _name = "odoograph.causal.store"
    _description = "Private causal evidence and authorized projection"

    def init(self):
        self.env.cr.execute(storage.DDL)

    @api.model
    def _expire_evidence(self):
        storage.replay_losses(self.env.registry)
        days = max(1, min(30, self.env["ir.config_parameter"].sudo().get_int("odoograph.causal.retention_days", 7)))
        for table in ("odoograph_causal_event", "odoograph_causal_marker", "odoograph_causal_loss"):
            self.env.cr.execute(SQL("DELETE FROM %s WHERE created_at < now() - %s * interval '1 day'",
                                    SQL.identifier(table), days))

    def _check_reader(self):
        if self.env.cr.dbname != DATABASE or self.env.su or not self.env.user.has_group(
            "odoograph_causal_lab.group_reader"
        ):
            raise AccessError(self.env._("The causal evidence is unavailable."))

    def _can_read(self, event):
        env = self.env
        if event.get("requester") != env.uid or event.get("company") not in env.companies.ids:
            return False
        if event.get("model") not in MODELS:
            return False
        record = env[event["model"]].browse(event["record"])
        if not record.exists() or not record.has_access("read") or record.company_id.id != event["company"]:
            return False
        return all(name in record._fields and record._has_field_access(record._fields[name], "read")
                   for name in event["fields"])

    @api.model
    def recent(self, limit=20):
        self._check_reader()
        self.env.cr.execute("""
            SELECT payload FROM odoograph_causal_event
             WHERE kind = 'origin' AND (payload->>'requester')::int = %s
               AND (payload->>'company')::int = ANY(%s)
             ORDER BY created_at DESC LIMIT %s
        """, (self.env.uid, self.env.companies.ids, max(1, min(50, int(limit)))))
        return [{"id": event["execution"], "family": event["family"], "coverage": "observed_origin"}
                for event, in self.env.cr.fetchall()]

    @api.model
    def execution(self, execution_id, operation_offset=0, effect_offset=0, page_size=25):
        self._check_reader()
        operation_offset = max(0, int(operation_offset))
        effect_offset = max(0, int(effect_offset))
        page_size = max(1, min(100, int(page_size)))
        self.env.cr.execute("""
            SELECT payload FROM odoograph_causal_event WHERE execution = %s AND kind = 'origin'
        """, (execution_id,))
        row = self.env.cr.fetchone()
        if not row or row[0]["requester"] != self.env.uid or row[0]["company"] not in self.env.companies.ids:
            return {"id": execution_id, "observed": False, "coverage": "unknown", "effects": [], "sources": []}
        origin = row[0]
        self.env.cr.execute("""
            SELECT e.id, e.payload, m.payload, pg_xact_status((e.payload->>'transaction')::xid8),
                   m.terminal_version_matches
              FROM odoograph_causal_event e LEFT JOIN odoograph_causal_marker m USING (id)
             WHERE e.execution = %s AND e.kind = 'prepared'
             ORDER BY e.created_at, e.id LIMIT %s OFFSET %s
        """, (execution_id, page_size + 1, effect_offset))
        rows = self.env.cr.fetchall()
        effects_truncated = len(rows) > page_size
        rows = rows[:page_size]
        effects, refs = [], []
        epoch = self.env["ir.config_parameter"].sudo().get_str(EPOCH)
        for event_id, prepared, marker, status, terminal_match in rows:
            if not self._can_read(prepared):
                continue
            record = self.env[prepared["model"]].browse(prepared["record"])
            observed = observe(record)
            witness = {"model": record._name, "record": record.id, "database": self.env.cr.dbname,
                       "epoch": epoch, "version": observed["version"]} if observed else None
            refs.append({"id": "causal:" + event_id, "type": "prepared"})
            effects.append({"model": record._name, "record": record.id, "fields": prepared["fields"],
                            "operation": prepared["verb"], "operation_id": prepared["operation"],
                            "parent_operation": prepared["parent_operation"],
                            "evidence": refs[-1]["id"],
                            **evidence.reconcile(prepared, marker, witness, status, terminal_match)})
        self.env.cr.execute("""
            SELECT payload FROM odoograph_causal_event
             WHERE execution = %s AND kind IN ('attempt', 'returned', 'denied')
             ORDER BY created_at, id LIMIT %s OFFSET %s
        """, (execution_id, page_size + 1, operation_offset))
        operation_rows = self.env.cr.fetchall()
        operations_truncated = len(operation_rows) > page_size
        operation_rows = operation_rows[:page_size]
        operations = {}
        for item, in operation_rows:
            records = [key for key in item["records"] if self._can_read({**item, "record": key})]
            if not records:
                # Create attempts have no record ID yet. Only effects the reader can see may expose the operation.
                records = [effect["record"] for effect in effects if effect["operation_id"] == item["operation"]]
            if not records:
                continue
            operator = operations.setdefault(item["operation"], {
                "id": item["operation"], "operation": item["verb"], "model": item["model"], "records": records,
                "stage": "unknown", "authorization": "unknown", "effects": [],
                "requester": item.get("requester"), "execution_actor": item.get("execution_actor"),
                "write_actor": item.get("write_actor"),
            })
            if item["kind"] == "attempt":
                operator["stage"] = "attempted"
            elif item["kind"] in {"returned", "denied"}:
                operator["stage"] = item["kind"]
                if item["kind"] == "denied":
                    operator["authorization"] = "denied"
        for effect in effects:
            if operator := operations.get(effect["operation_id"]):
                operator["effects"].append(effect["evidence"])
        self.env.cr.execute("SELECT count(*) FROM odoograph_causal_loss WHERE execution = %s", (execution_id,))
        loss_count = self.env.cr.fetchone()[0]
        self.env.cr.execute("""
            SELECT payload->>'outcome' FROM odoograph_causal_event
             WHERE execution = %s AND kind = 'origin_outcome' ORDER BY created_at DESC LIMIT 1
        """, (execution_id,))
        outcome_row = self.env.cr.fetchone()
        return {"schema": "odoograph.causal.execution.v1", "id": execution_id, "family": origin["family"],
                "observed": True, "coverage": "partial", "outcome": outcome_row[0] if outcome_row else "unknown",
                "operations": list(operations.values()), "effects": effects, "sources": refs,
                "recorded_losses": loss_count,
                "native_session": origin["session"], "parent_session": origin["parent_session"],
                "requester": origin["requester"], "execution_actor": origin["execution_actor"],
                "operations_truncated": operations_truncated, "effects_truncated": effects_truncated,
                "next_operation_offset": operation_offset + len(operation_rows) if operations_truncated else None,
                "next_effect_offset": effect_offset + len(rows) if effects_truncated else None,
                "limit": "Enrolled ORM effects only; unobserved effects remain unknown."}

    @api.model
    def resolve(self, reference):
        self._check_reader()
        if not isinstance(reference, str) or not reference.startswith("causal:"):
            return None
        self.env.cr.execute("""
            SELECT payload FROM odoograph_causal_event WHERE id = %s AND kind = 'prepared'
        """, (reference.removeprefix("causal:"),))
        row = self.env.cr.fetchone()
        return row[0] if row and self._can_read(row[0]) else None
