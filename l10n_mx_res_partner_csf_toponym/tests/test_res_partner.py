# Copyright 2026 Jarsa
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import base64
from unittest.mock import patch

from odoo.tests import TransactionCase
from odoo.tools.misc import file_open


class TestResPartner(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.state = cls.env.ref("base.state_mx_qro")
        city = cls.env["res.city"].create(
            {
                "name": "CSF Test City",
                "state_id": cls.state.id,
                "country_id": cls.env.ref("base.mx").id,
            }
        )
        # The catalog of Correos de México is not downloaded in the tests.
        cls.env["res.city.zip"].search([("name", "=", "76100")]).unlink()
        cls.centro, cls.jurica = cls.env["res.city.zip"].create(
            [
                {
                    "name": "76100",
                    "city_id": city.id,
                    "l10n_mx_edi_colony": "Centro",
                    "l10n_mx_edi_colony_code": "0001",
                },
                {
                    "name": "76100",
                    "city_id": city.id,
                    "l10n_mx_edi_colony": "Jurica",
                    "l10n_mx_edi_colony_code": "0002",
                },
            ]
        )

    def test_csf_fills_zip_location(self):
        with file_open("l10n_mx_res_partner_csf/tests/demo.pdf", "rb") as pdf:
            partner = self.env["res.partner"].new(
                {"l10n_mx_csf_file": base64.b64encode(pdf.read())}
            )
        partner._onchange_l10n_mx_csf_file()
        self.assertEqual(partner.vat, "OSI220401JP1")
        self.assertEqual(partner.zip_id, self.jurica)
        self.assertEqual(partner.zip, "76100")
        self.assertEqual(partner.city, "CSF Test City")
        self.assertEqual(partner.state_id, self.state)
        self.assertEqual(partner.country_id, self.env.ref("base.mx"))
        self.assertEqual(partner.l10n_mx_edi_colony, "Jurica")
        self.assertEqual(partner.l10n_mx_edi_colony_code, "0002")
        # The colony is not repeated in the street2: the CSF has no interior number.
        self.assertFalse(partner.street2)

    def test_csf_unknown_colony_or_zip(self):
        partner = self.env["res.partner"]
        text = (
            "Código Postal:76100\nNúmero Interior: 4\nNombre de la Colonia: NO EXISTE\n"
        )
        # Several locations and none of the colony: the user chooses it.
        vals = partner._l10n_mx_csf_prepare_values(text)
        self.assertFalse(vals["zip_id"])
        self.assertEqual(vals["zip"], "76100")
        self.assertEqual(vals["street2"], "4 NO EXISTE")
        # The only location of the postal code is taken.
        self.centro.unlink()
        vals = partner._l10n_mx_csf_prepare_values(text)
        self.assertEqual(vals["zip_id"], self.jurica.id)
        self.assertEqual(vals["street2"], "4")
        vals = partner._l10n_mx_csf_prepare_values(text.replace("76100", "99999"))
        self.assertFalse(vals["zip_id"])

    def test_csf_reload_drops_old_location(self):
        partner = self.env["res.partner"].new({"zip_id": self.jurica.id})
        self.assertEqual(partner.l10n_mx_edi_colony, "Jurica")
        partner.l10n_mx_csf_file = base64.b64encode(b"%PDF")
        text = (
            "CÉDULA DE IDENTIFICACIÓN FISCAL\n\nGODE561231GR8\nCódigo Postal:76100\n"
            "Nombre de la Colonia: NO EXISTE\n"
        )
        with patch(
            "odoo.addons.l10n_mx_res_partner_csf.models.res_partner.extract_text",
            return_value=text,
        ):
            partner._onchange_l10n_mx_csf_file()
        self.assertFalse(partner.zip_id)
        self.assertFalse(partner.l10n_mx_edi_colony)
        self.assertEqual(partner.zip, "76100")
        self.assertEqual(partner.street2, "NO EXISTE")
