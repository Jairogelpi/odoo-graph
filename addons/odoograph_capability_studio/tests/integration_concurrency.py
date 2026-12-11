"""Local Odoo-shell integration check for committed and concurrent runtime effects.

Run only against the isolated validation database. The script commits synthetic
records and leaves them as bounded lab evidence; it never sends communications
or creates accounting/payment effects.
"""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from uuid import uuid4

from odoo import SUPERUSER_ID, api, fields
from psycopg2.errors import SerializationFailure


def _invoice(env, company, suffix):
    Account = env["account.account"].with_company(company)
    receivable = Account.search([("account_type", "=", "asset_receivable"), ("reconcile", "=", True)], limit=1)
    income = Account.search([("account_type", "=", "income")], limit=1)
    journal = env["account.journal"].search([("company_id", "=", company.id), ("type", "=", "sale")], limit=1)
    if not receivable or not income or not journal:
        raise RuntimeError("The isolated validation company needs receivable/income accounts and a sales journal")
    partner = env["res.partner"].create({
        "name": "Synthetic independent-witness customer " + suffix,
        "company_id": company.id,
        "property_account_receivable_id": receivable.id,
    })
    invoice_date = fields.Date.today() - timedelta(days=30)
    invoice = env["account.move"].create({
        "move_type": "out_invoice", "company_id": company.id, "journal_id": journal.id,
        "partner_id": partner.id, "invoice_date": invoice_date,
        "invoice_date_due": invoice_date + timedelta(days=10),
        "invoice_line_ids": [(0, 0, {"name": "Synthetic integration line", "quantity": 1,
                                     "price_unit": 37.25, "account_id": income.id})],
    })
    invoice.action_post()
    return invoice


def _snapshot(registry, company_id, invoice_id, user_id):
    with registry.cursor() as cr:
        cr.execute("SELECT count(*) FROM account_move WHERE company_id = %s", [company_id])
        moves = cr.fetchone()[0]
        cr.execute("SELECT amount_residual, payment_state FROM account_move WHERE id = %s", [invoice_id])
        invoice_state = cr.fetchone()
        counts = {}
        for table in ("mail_mail", "sms_sms"):
            cr.execute("SELECT to_regclass(%s)", ["public." + table])
            if cr.fetchone()[0]:
                cr.execute("SELECT count(*) FROM " + table + " WHERE create_uid = %s", [user_id])
                counts[table] = cr.fetchone()[0]
        return {"moves": moves, "invoice": invoice_state, "queues": counts}


def _concurrent(registry, barrier, callback):
    def invoke():
        barrier.wait(timeout=10)
        for attempt in range(3):
            try:
                with registry.cursor() as cr:
                    env = api.Environment(cr, callback["uid"], callback.get("context", {}))
                    result = callback["call"](env)
                    cr.commit()
                    return {"result": result, "serialization_retries": attempt}
            except SerializationFailure:
                if attempt == 2:
                    return {"raised": "SerializationFailure", "retries_exhausted": True}
            except Exception as error:
                return {"raised": type(error).__name__, "message": str(error)[:160]}

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(invoke) for _ in range(2)]
        return [future.result(timeout=30) for future in futures]


def run_capability_integration(env):
    registry = env.registry
    company = env.company
    suffix = uuid4().hex[:10]
    manager = env.ref("odoograph_capability_studio.group_capability_manager")
    user = env["res.users"].sudo().create({
        "name": "Synthetic runtime integration " + suffix,
        "login": "capability-runtime-" + suffix,
        "company_id": company.id,
        "company_ids": [(6, 0, [company.id])],
        "group_ids": [(6, 0, [manager.id])],
    })
    invoice = _invoice(env, company, suffix)
    studio = env["odoograph.capability"].with_user(user).with_company(company)
    proposal = studio.create_from_intent("Gestionar facturas de cliente vencidas")
    studio.validate_draft(proposal["version_id"])
    env.cr.commit()
    approval_barrier = Barrier(2)
    approval_results = _concurrent(registry, approval_barrier, {
        "uid": user.id, "context": {"allowed_company_ids": [company.id]},
        "call": lambda request_env: request_env["odoograph.capability"].approve_version(proposal["version_id"]),
    })
    with registry.cursor() as cr:
        verify_env = api.Environment(cr, SUPERUSER_ID, {"allowed_company_ids": [company.id]})
        version = verify_env["odoograph.capability.version"].browse(proposal["version_id"])
        approval_count = verify_env["odoograph.capability.approval"].search_count([
            ("version_id", "=", proposal["version_id"]), ("approval_type", "=", "publication"),
            ("contract_digest", "=", version.contract_digest), ("decision", "=", "approve"),
        ])
        if version.state != "approved" or approval_count != 1:
            raise AssertionError("Concurrent approval did not produce exactly one exact-digest approval")
    env.cr.rollback()
    env.invalidate_all()
    studio = env["odoograph.capability"].with_user(user).with_company(company)
    studio.publish_version(proposal["version_id"])
    env.cr.commit()

    business_date = invoice.invoice_date_due + timedelta(days=1)
    preview = studio.preview_collections(proposal["version_id"], fields.Date.to_string(business_date))
    effect = next(item for item in preview["items"] if item["invoice_id"] == invoice.id)
    env.cr.commit()
    before = _snapshot(registry, company.id, invoice.id, user.id)

    barrier = Barrier(2)
    concurrent_results = _concurrent(registry, barrier, {
        "uid": user.id, "context": {"allowed_company_ids": [company.id]},
        "call": lambda request_env: request_env["odoograph.capability"].confirm_run(
            preview["id"], [effect["id"]]),
    })
    with registry.cursor() as cr:
        verify_env = api.Environment(cr, SUPERUSER_ID, {"allowed_company_ids": [company.id]})
        run = verify_env["odoograph.capability.run"].browse(preview["id"])
        activities = verify_env["mail.activity"].search([
            ("res_model", "=", "account.move"), ("res_id", "=", invoice.id),
            ("user_id", "=", user.id), ("summary", "=", "Seguimiento de cobro pendiente"),
        ])
        if run.state != "completed" or run.verification_state != "confirmed" or len(activities) != 1:
            raise AssertionError("Independent post-commit witness did not confirm exactly one approved activity")
        activity = activities[0]
        if activity.activity_type_id != verify_env.ref("mail.mail_activity_data_todo"):
            raise AssertionError("The committed activity type differs from the approved effect")
        after = _snapshot(registry, company.id, invoice.id, user.id)
        if before["moves"] != after["moves"] or before["invoice"] != after["invoice"]:
            raise AssertionError("The capability changed accounting or payment state")
        if before["queues"] != after["queues"]:
            raise AssertionError("The capability enqueued outbound mail or SMS")
        committed_activity_id = activity.id
        committed_run_state = run.state

    # Race old-version confirmation against publication of a new approved
    # version. The outcome must be either a completed old run before activation
    # or a denial after activation; no stale version may write afterward.
    activation_invoice = _invoice(env, company, suffix + "-activation-race")
    activation_preview = studio.preview_collections(
        proposal["version_id"], fields.Date.to_string(activation_invoice.invoice_date_due + timedelta(days=1)))
    activation_effect = next(item for item in activation_preview["items"]
                             if item["invoice_id"] == activation_invoice.id)
    retire_invoice = _invoice(env, company, suffix + "-retire-race")
    retire_preview = studio.preview_collections(
        proposal["version_id"], fields.Date.to_string(retire_invoice.invoice_date_due + timedelta(days=1)))
    retire_effect = next(item for item in retire_preview["items"]
                         if item["invoice_id"] == retire_invoice.id)
    revision = studio.create_draft_revision(proposal["capability_id"])
    studio.validate_draft(revision["id"])
    studio.approve_version(revision["id"])
    env.cr.commit()
    activation_barrier = Barrier(2)

    def activate_call(request_env):
        return request_env["odoograph.capability"].publish_version(revision["id"])

    def confirm_old_call(request_env):
        return request_env["odoograph.capability"].confirm_run(
            activation_preview["id"], [activation_effect["id"]])

    activation_results = _concurrent_pair(registry, activation_barrier, user.id, company.id,
                                            confirm_old_call, activate_call)
    with registry.cursor() as cr:
        verify_env = api.Environment(cr, SUPERUSER_ID, {"allowed_company_ids": [company.id]})
        activation_run = verify_env["odoograph.capability.run"].browse(activation_preview["id"])
        activation_activity_count = verify_env["mail.activity"].search_count([
            ("res_model", "=", "account.move"), ("res_id", "=", activation_invoice.id),
            ("user_id", "=", user.id), ("summary", "=", "Seguimiento de cobro pendiente"),
        ])
        if activation_run.state == "completed" and activation_activity_count != 1:
            raise AssertionError("Activation race committed run is missing its activity")
        if activation_run.state == "denied" and activation_activity_count != 0:
            raise AssertionError("A superseded version created an activity")
        if activation_run.state not in {"completed", "denied"}:
            raise AssertionError("Activation race reached an unexpected state: " + activation_run.state)
        activation_run_state = activation_run.state
    retire_barrier = Barrier(2)

    def confirm_retiring_version_call(request_env):
        return request_env["odoograph.capability"].confirm_run(retire_preview["id"], [retire_effect["id"]])

    def retire_version_call(request_env):
        return request_env["odoograph.capability.version"].browse(proposal["version_id"]).action_retire()

    retire_results = _concurrent_pair(registry, retire_barrier, user.id, company.id,
                                       confirm_retiring_version_call, retire_version_call)
    with registry.cursor() as cr:
        verify_env = api.Environment(cr, SUPERUSER_ID, {"allowed_company_ids": [company.id]})
        retired_version = verify_env["odoograph.capability.version"].browse(proposal["version_id"])
        retire_run = verify_env["odoograph.capability.run"].browse(retire_preview["id"])
        retire_activity_count = verify_env["mail.activity"].search_count([
            ("res_model", "=", "account.move"), ("res_id", "=", retire_invoice.id),
            ("user_id", "=", user.id), ("summary", "=", "Seguimiento de cobro pendiente"),
        ])
        if retired_version.state != "retired":
            raise AssertionError("The published superseded version did not retire")
        retired_version_state = retired_version.state
        if retire_run.state != "denied" or retire_activity_count != 0:
            raise AssertionError("The concurrent retirement did not block the pending stale-version run")
        retire_run_state = retire_run.state
    # The shell cursor predates the independent requests and uses repeatable
    # read; start a fresh snapshot before constructing the next race fixture.
    env.cr.rollback()
    env.invalidate_all()

    # Race confirmation against cancellation for another preview. Both requests
    # use independent PostgreSQL cursors and commit independently.
    second_invoice = _invoice(env, company, suffix + "-cancel-race")
    cancel_preview = studio.preview_collections(
        revision["id"], fields.Date.to_string(second_invoice.invoice_date_due + timedelta(days=1)))
    cancel_effect = next(item for item in cancel_preview["items"] if item["invoice_id"] == second_invoice.id)
    env.cr.commit()
    race_barrier = Barrier(2)

    def confirm_call(request_env):
        return request_env["odoograph.capability"].confirm_run(cancel_preview["id"], [cancel_effect["id"]])

    def cancel_call(request_env):
        return request_env["odoograph.capability"].cancel_run(cancel_preview["id"])

    confirm_result, cancel_result = _concurrent_pair(registry, race_barrier, user.id, company.id,
                                                       confirm_call, cancel_call)
    with registry.cursor() as cr:
        verify_env = api.Environment(cr, SUPERUSER_ID, {"allowed_company_ids": [company.id]})
        race_run = verify_env["odoograph.capability.run"].browse(cancel_preview["id"])
        race_activities = verify_env["mail.activity"].search_count([
            ("res_model", "=", "account.move"), ("res_id", "=", second_invoice.id),
            ("user_id", "=", user.id), ("summary", "=", "Seguimiento de cobro pendiente"),
        ])
        if race_run.state == "cancelled" and race_activities != 0:
            raise AssertionError("A cancelled run created an activity")
        if race_run.state == "completed" and race_activities != 1:
            raise AssertionError("A confirmed run did not create exactly one activity")
        if race_run.state not in {"cancelled", "completed"}:
            raise AssertionError("Confirm/cancel race reached an unexpected terminal state: " + race_run.state)
        confirm_cancel_state = race_run.state

    def brief(value):
        if "raised" in value:
            return {key: value[key] for key in ("raised", "message", "retries_exhausted") if key in value}
        payload = value.get("result") or {}
        return {key: payload.get(key) for key in ("state", "verification_state")}

    print({"status": "passed", "run_id": preview["id"], "activity_id": committed_activity_id,
           "post_commit_state": committed_run_state, "concurrent_confirm": [brief(x) for x in concurrent_results],
           "concurrent_approval": [brief(x) for x in approval_results],
           "activation_race_state": activation_run_state, "activation_race_results": [brief(x) for x in activation_results],
           "retire_race_state": retire_run_state, "retired_version_state": retired_version_state,
           "retire_race_results": [brief(x) for x in retire_results],
           "confirm_cancel_state": confirm_cancel_state,
           "confirm_cancel_results": [brief(confirm_result), brief(cancel_result)],
           "forbidden_effect_witnesses": {"mail_queue_unchanged": True, "sms_queue_unchanged": True,
                                           "account_move_count_unchanged": True,
                                           "invoice_financial_state_unchanged": True}})


def _concurrent_pair(registry, barrier, uid, company_id, left, right):
    def invoke(callback):
        barrier.wait(timeout=10)
        for attempt in range(3):
            try:
                with registry.cursor() as cr:
                    request_env = api.Environment(cr, uid, {"allowed_company_ids": [company_id]})
                    result = callback(request_env)
                    cr.commit()
                    return {"result": result, "serialization_retries": attempt}
            except SerializationFailure:
                if attempt == 2:
                    return {"raised": "SerializationFailure", "retries_exhausted": True}
            except Exception as error:
                return {"raised": type(error).__name__, "message": str(error)[:160]}

    with ThreadPoolExecutor(max_workers=2) as pool:
        confirm_future = pool.submit(invoke, left)
        cancel_future = pool.submit(invoke, right)
        return confirm_future.result(timeout=30), cancel_future.result(timeout=30)


run_capability_integration(env)
