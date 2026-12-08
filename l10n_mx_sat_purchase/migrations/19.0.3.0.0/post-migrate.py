# Copyright 2026 Jarsa
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import SUPERUSER_ID, Command, api


def migrate(cr, version):
    """From the invoice wizard of the fork (19.0.2.0.0): the purchase users
    billed the CFDIs, the reconciliation screen asks for its own group."""
    if not version or not version.startswith("19.0.2."):
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    buyers = env.ref("purchase.group_purchase_user").all_user_ids.filtered(
        lambda user: not user.share
    )
    env.ref("l10n_mx_sat_purchase.group_sat_purchase_reconcile").write(
        {"user_ids": [Command.link(user.id) for user in buyers]}
    )
