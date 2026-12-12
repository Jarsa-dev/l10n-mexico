# Copyright 2026 Jarsa
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
import base64

from odoo.tools import SQL

COLUMNS = ("l10n_mx_sat_fiel_cer", "l10n_mx_sat_fiel_key")


def migrate(cr, version):
    """Store the FIEL files in DER, as 20.0 binary columns hold raw bytes.

    Columns still in base64 are decoded; DER files (an ASN.1 sequence starts
    with 0x30) are left alone, so the script can run again.
    """
    if not version:
        return
    for column in COLUMNS:
        cr.execute(
            SQL(
                "SELECT id, %(column)s FROM res_company WHERE %(column)s IS NOT NULL",
                column=SQL.identifier(column),
            )
        )
        for company_id, value in cr.fetchall():
            value = bytes(value)
            if value.startswith(b"\x30"):
                continue
            cr.execute(
                SQL(
                    "UPDATE res_company SET %s = %s WHERE id = %s",
                    SQL.identifier(column),
                    base64.b64decode(value),
                    company_id,
                )
            )
