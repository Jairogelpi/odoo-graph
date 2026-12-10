"""Use the native ORM to check an operation under a specified identity and company."""

import json

from odoo import Command, SUPERUSER_ID
from odoo.exceptions import AccessError


assert env.cr.dbname == "inv00_lab"


def check(user_id, model, record_id, company_id, operation):
    if operation not in {"read", "write", "unlink"}:
        raise ValueError("Unsupported operation")
    if model not in env.registry.models:
        raise ValueError("Unknown model in the reference database")
    user = env["res.users"].sudo().browse(user_id).exists()
    if not user or not user.active or user.id == SUPERUSER_ID:
        raise ValueError("Select an active user other than the superuser")
    if company_id not in user.company_ids.ids:
        return {"allowed": False, "reason": "company_not_authorized", "sudo": False}
    record = env[model].with_user(user).with_context(
        allowed_company_ids=[company_id], active_company_ids=[company_id],
    ).sudo(False).browse(record_id)
    if not record.sudo().exists():
        raise ValueError("Unknown record in the reference database")
    try:
        record.check_access(operation)
    except AccessError:
        reason = "orm_access_denied"
    else:
        reason = "orm_access_granted"
    return {"allowed": reason == "orm_access_granted", "reason": reason, "sudo": record.env.su}


def validation():
    base_group = env.ref("base.group_user")
    contacts_group = env.ref("base.group_partner_manager")
    company = env["res.company"].create({"name": "INV00 permission validation company"})
    category = env["res.partner.category"].create({"name": "INV00 permission validation category"})
    user = env["res.users"].with_context(no_reset_password=True, tracking_disable=True).create({
        "name": "INV00 scoped permission test",
        "login": "inv00_scoped_permission_validation",
        "company_id": company.id, "company_ids": [Command.set(company.ids)],
        "group_ids": [Command.set((base_group | contacts_group).ids)],
    })
    args = (user.id, category._name, category.id, company.id, "write")
    before = check(*args)
    user.write({"group_ids": [Command.unlink(contacts_group.id)]})
    after = check(*args)
    assert before == {"allowed": True, "reason": "orm_access_granted", "sudo": False}
    assert after == {"allowed": False, "reason": "orm_access_denied", "sudo": False}
    assert category.name == "INV00 permission validation category"
    return {
        "database": env.cr.dbname, "model": category._name, "operation": "write",
        "record_kind": "synthetic category", "after_rollback": "fixtures discarded",
        "before_revocation": before, "after_revocation": after, "no_business_write": True,
    }


try:
    result = validation() if INV00_PERMISSION_INPUT is None else check(**INV00_PERMISSION_INPUT)
    print("INV00_PERMISSION_JSON=" + json.dumps(result))
finally:
    env.cr.rollback()
