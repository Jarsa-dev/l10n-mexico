# Copyright 2026 Jarsa
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import base64
from unittest.mock import patch

from odoo.tests import Form, TransactionCase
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
        # The colony is in the ZIP location, not in the street2.
        self.assertFalse(partner.street2)

    def test_csf_choose_zip_location(self):
        partner = self.env["res.partner"]
        text = (
            "Código Postal:76100\nNombre de Vialidad: ANTEA\nNúmero Interior: 4\n"
            "Nombre de la Colonia:\nNombre de la Localidad: QUERETARO\n"
            "Nombre del Municipio o Demarcación Territorial: CSF OTHER CITY\n"
        )
        other = self.env["res.city.zip"].create(
            {
                "name": "76100",
                "city_id": self.centro.city_id.copy({"name": "CSF Other City"}).id,
                "l10n_mx_edi_colony": "Lomas",
            }
        )
        # Without colony nor hint in the street: the first one of the municipality.
        vals = partner._l10n_mx_csf_prepare_values(text)
        self.assertEqual(vals["zip_id"], other.id)
        self.assertFalse(vals["street2"])
        self.assertEqual(vals["street_number2"], "4")
        # Only a whole word of the street is a colony.
        vals = partner._l10n_mx_csf_prepare_values(
            text.replace("ANTEA", "ANTEA CENTROS")
        )
        self.assertEqual(vals["zip_id"], other.id)
        # The colony is in the street of the CSF.
        vals = partner._l10n_mx_csf_prepare_values(
            text.replace("ANTEA", "ANTEA JURICA")
        )
        self.assertEqual(vals["zip_id"], self.jurica.id)
        # A colony of the CSF matches without accents nor case.
        vals = partner._l10n_mx_csf_prepare_values(
            text.replace("Colonia:", "Colonia: CÉNTRO")
        )
        self.assertEqual(vals["zip_id"], self.centro.id)
        # Unknown colony and municipality: the first location of the postal code.
        vals = partner._l10n_mx_csf_prepare_values(
            text.replace("CSF OTHER CITY", "NO EXISTE")
        )
        self.assertEqual(vals["zip_id"], self.centro.id)
        # A postal code that is not in the catalog keeps the address of the CSF.
        vals = partner._l10n_mx_csf_prepare_values(text.replace("76100", "99999"))
        self.assertFalse(vals["zip_id"])
        self.assertEqual(vals["zip"], "99999")

    def test_csf_reload_drops_old_location(self):
        partner = self.env["res.partner"].new({"zip_id": self.jurica.id})
        self.assertEqual(partner.l10n_mx_edi_colony, "Jurica")
        partner.l10n_mx_csf_file = base64.b64encode(b"%PDF")
        text = (
            "CÉDULA DE IDENTIFICACIÓN FISCAL\n\nGODE561231GR8\nCódigo Postal:99999\n"
            "Nombre de la Colonia: NO EXISTE\n"
        )
        with patch(
            "odoo.addons.l10n_mx_res_partner_csf.models.res_partner.extract_text",
            return_value=text,
        ):
            partner._onchange_l10n_mx_csf_file()
        self.assertFalse(partner.zip_id)
        self.assertFalse(partner.l10n_mx_edi_colony)
        self.assertEqual(partner.zip, "99999")
        self.assertEqual(partner.street2, "NO EXISTE")

    def test_csf_street_parts_saved(self):
        # The address form of Mexico has the parts of the street: they are saved.
        self.env.company.country_id = self.env.ref("base.mx")
        self.env.registry.clear_cache("templates")
        text = (
            "RFC:\nABC010203XY4\nDenominación/Razón Social:\nCOMERCIAL FICTICIA\n"
            "Código Postal:76100\nTipo de Vialidad: CARRETERA (CARR.)\n"
            "Nombre de Vialidad: LOS ALAMOS\nNúmero Exterior: KILOMETRO\n"
            "Número Interior:10\nNombre de la Colonia: JURICA\n"
        )
        form = Form(self.env["res.partner"])
        self.assertIn("street_name", form._view["fields"])
        with patch(
            "odoo.addons.l10n_mx_res_partner_csf.models.res_partner.extract_text",
            return_value=text,
        ):
            form.l10n_mx_csf_file = base64.b64encode(b"%PDF")
        partner = form.save()
        self.assertEqual(partner.street_name, "CARRETERA (CARR.) LOS ALAMOS")
        self.assertEqual(partner.street_number, "KILOMETRO")
        self.assertEqual(partner.street_number2, "10")
        self.assertEqual(partner.street, "CARRETERA (CARR.) LOS ALAMOS KILOMETRO - 10")
        self.assertEqual(partner.zip_id, self.jurica)
        self.assertFalse(partner.street2)
