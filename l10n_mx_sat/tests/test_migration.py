# Copyright 2026 Jarsa
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
import base64
import importlib.util
from pathlib import Path

from odoo.tests import tagged
from odoo.tests.common import TransactionCase

CER = b"\x30\x82\x06\x4b-cer"
KEY = b"\x30\x82\x05\x0e-key"


@tagged("post_install", "-at_install")
class TestMigration(TransactionCase):
    def _migrate(self):
        path = (
            Path(__file__).resolve().parents[1]
            / "migrations"
            / "20.0.1.0.0"
            / "post-migrate.py"
        )
        spec = importlib.util.spec_from_file_location("l10n_mx_sat_migrate_fiel", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.migrate(self.env.cr, "19.0.2.0.0")
        self.env.invalidate_all()

    def test_fiel_to_der(self):
        company = self.env.company
        # 19.0 stored the certificate in base64; the key is already DER
        self.env.cr.execute(
            "UPDATE res_company SET l10n_mx_sat_fiel_cer = %s, "
            "l10n_mx_sat_fiel_key = %s WHERE id = %s",
            (base64.b64encode(CER), KEY, company.id),
        )
        for __ in range(2):  # idempotent
            self._migrate()
            company = company.sudo()
            self.assertEqual(company.l10n_mx_sat_fiel_cer.content, CER)
            self.assertEqual(company.l10n_mx_sat_fiel_key.content, KEY)
