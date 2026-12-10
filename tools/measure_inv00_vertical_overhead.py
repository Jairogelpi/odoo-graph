"""Pass to Odoo Shell on inv00_lab. Compare paired instrumented native fixture writes."""

import json
from statistics import median
from time import perf_counter_ns
from uuid import uuid4


assert env.cr.dbname == "inv00_lab"
assert not env["base.automation"].sudo().search_count([("active","=",True)])
admin = env.ref("base.user_admin")
company = admin.company_id
quiet = {"allowed_company_ids":[company.id],"mail_create_nosubscribe":True,"tracking_disable":True}
row_tag = "INV13-overhead-" + uuid4().hex[:12]


class FixtureRollback(Exception):
    pass


def trial(record, capture):
    started = perf_counter_ns()
    extra = 0
    change = [{"model_name":"sale.order","domain":repr([("id","=",record.id)]),
               "changes":[{"field":"client_order_ref","value":row_tag+" probe"}]}]
    try:
        with env.cr.savepoint():
            native = record.env["ai.tool"]
            if capture:
                before_sql = perf_counter_ns()
                env.cr.execute("SELECT client_order_ref, xmin::text FROM sale_order WHERE id = %s",(record.id,))
                before = env.cr.fetchone()
                extra += perf_counter_ns()-before_sql
            native._ai_tool_update_records({"tool_request_confirmed":True},"INV13 fixture",[],change)
            if capture:
                after_sql = perf_counter_ns()
                env.cr.execute("SELECT client_order_ref, write_uid, xmin::text FROM sale_order WHERE id = %s",(record.id,))
                after = env.cr.fetchone()
                extra += perf_counter_ns()-after_sql
                assert before[0] == row_tag and after[0] == row_tag+" probe" and after[1] == admin.id
            raise FixtureRollback
    except FixtureRollback:
        pass
    assert record.client_order_ref == row_tag
    return {"elapsed_ms":(perf_counter_ns()-started)/1_000_000,"witness_query_ms":extra/1_000_000}


try:
    partner = env["res.partner"].sudo().with_context(quiet).create({"name":row_tag,"company_id":company.id})
    sale = env["sale.order"].sudo().with_context(quiet).create({
        "partner_id":partner.id,"company_id":company.id,"client_order_ref":row_tag,
    }).with_user(admin)
    env.flush_all()
    paired = []
    for index in range(6):
        order = ("control","capture") if index%2==0 else ("capture","control")
        paired.append({mode:trial(sale,mode=="capture") for mode in order})
finally:
    env.cr.rollback()

assert not env["sale.order"].sudo().search_count([("client_order_ref","=",row_tag)])
print("INV13_OVERHEAD " + json.dumps({
    "pairs":paired,"median_control_ms":median(x["control"]["elapsed_ms"] for x in paired),
    "median_instrumented_ms":median(x["capture"]["elapsed_ms"] for x in paired),
    "median_paired_difference_ms":median(x["capture"]["elapsed_ms"]-x["control"]["elapsed_ms"] for x in paired),
    "median_direct_witness_cost_ms":median(x["capture"]["witness_query_ms"] for x in paired),
    "fixture_remaining":0,"provider_calls":0,"scope":"native sale draft write, same open transaction, rolled back pairs",
}))
