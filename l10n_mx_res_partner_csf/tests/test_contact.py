# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

import base64
from unittest.mock import patch

from odoo.exceptions import UserError
from odoo.tests import Form, TransactionCase
from odoo.tools import mute_logger
from odoo.tools.misc import file_open


class TestContact(TransactionCase):
    def test_csf_fills_new_contact(self):
        with file_open("l10n_mx_res_partner_csf/tests/demo.pdf", "rb") as pdf:
            csf = base64.b64encode(pdf.read())
        form = Form(self.env["res.partner"])
        form.l10n_mx_csf_file = csf
        self.assertEqual(form.vat, "OSI220401JP1")
        self.assertEqual(form.name, "OPEN SOURCE INTEGRATORS")
        self.assertEqual(form.company_type, "company")
        self.assertEqual(form.zip, "76100")
        self.assertEqual(form.street, "AVENIDA (AV.) ANTEA 1032")
        self.assertEqual(form.street2, "JURICA")
        self.assertEqual(form.city, "QUERETARO")
        self.assertEqual(form.state_id, self.env.ref("base.state_mx_qro"))
        self.assertEqual(form.country_id, self.env.ref("base.mx"))
        # Nothing is saved until the user saves the form.
        self.assertFalse(self.env["res.partner"].search([("vat", "=", "OSI220401JP1")]))

    def test_csf_not_a_pdf(self):
        form = Form(self.env["res.partner"])
        with self.assertRaisesRegex(UserError, "could not be read"):
            form.l10n_mx_csf_file = base64.b64encode(b"not a pdf")
        # A PDF that is not a CSF has no RFC.
        with file_open("base/tests/minimal.pdf", "rb") as pdf:
            other = base64.b64encode(pdf.read())
        with (
            mute_logger("pdfminer.pdfpage"),
            self.assertRaisesRegex(UserError, "could not be read"),
        ):
            form.l10n_mx_csf_file = other

    def test_csf_replaces_address(self):
        partner = self.env["res.partner"].create(
            {"name": "Old name", "street2": "Old colony", "phone": "555"}
        )
        # Reloading a CSF replaces the address, empty parts included, and keeps
        # the fields that the CSF does not have.
        text = "CÉDULA DE IDENTIFICACIÓN FISCAL\n\nGODE561231GR8\nCódigo Postal:76100\n"
        with patch(
            "odoo.addons.l10n_mx_res_partner_csf.models.res_partner.extract_text",
            return_value=text,
        ):
            form = Form(partner)
            form.l10n_mx_csf_file = base64.b64encode(b"%PDF")
        self.assertEqual(form.vat, "GODE561231GR8")
        self.assertEqual(form.name, "Old name")
        self.assertFalse(form.street2)
        self.assertEqual(form.zip, "76100")
        self.assertEqual(form.phone, "555")

    def test_csf_person_and_long_state_name(self):
        text = (
            "CÉDULA DE IDENTIFICACIÓN FISCAL\n\nGODE561231GR8\n"
            "Número Interior: 4\n"
            "Nombre de la Entidad Federativa: CIUDAD DE MEXICO\n"
        )
        vals = self.env["res.partner"]._l10n_mx_csf_prepare_values(text)
        self.assertEqual(vals["company_type"], "person")
        self.assertEqual(vals["street2"], "4")
        self.assertEqual(vals["state_id"], self.env.ref("base.state_mx_df").id)
