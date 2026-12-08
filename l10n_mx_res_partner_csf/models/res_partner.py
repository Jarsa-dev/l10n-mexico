# Copyright (C) 2023 Open Source Integrators
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import base64
import io

from pdfminer.high_level import extract_text
from pdfminer.psparser import PSException

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools import remove_accents


class ResPartner(models.Model):
    _inherit = "res.partner"

    l10n_mx_csf_file = fields.Binary(
        string="Tax Status Certificate", attachment=True, copy=False
    )
    l10n_mx_csf_filename = fields.Char(
        string="Tax Status Certificate Filename", copy=False
    )

    @api.onchange("l10n_mx_csf_file")
    def _onchange_l10n_mx_csf_file(self):
        """Fill the partner with its CSF when it is uploaded, before saving it. The
        address is replaced by the one of the CSF; the other fields only take the
        values found in it."""
        if not self.l10n_mx_csf_file:
            return
        error = self.env._(
            "The CSF could not be read, upload the PDF issued by the SAT."
        )
        try:
            text = extract_text(io.BytesIO(base64.b64decode(self.l10n_mx_csf_file)))
        except PSException as err:
            raise UserError(error) from err
        vals = self._l10n_mx_csf_prepare_values(text)
        if not vals["vat"]:
            raise UserError(error)
        address_fields = self._address_fields()
        self.update(
            {
                key: value
                for key, value in vals.items()
                if value or key in address_fields
            }
        )

    @api.model
    def _l10n_mx_csf_value(self, text, label):
        """Value of the first "label: value" line of the CSF."""
        return next(
            (
                line.split(f"{label}:")[-1].strip()
                for line in text.splitlines()
                if f"{label}:" in line
            ),
            "",
        )

    @api.model
    def _l10n_mx_csf_prepare_values(self, text):
        """Values of the partner from the text of its CSF; extend it to fill more
        fields. Empty values are not written on the partner."""
        lines = text.split("\n")
        vat = name = ""
        for index, line in enumerate(lines):
            if "CÉDULA DE IDENTIFICACIÓN FISCAL" in line:
                vat = lines[index + 2].strip()
            elif "Registro Federal de Contribuyentes" in line:
                name = lines[index + 2].strip()
                if lines[index + 3] == "":
                    name += " " + lines[index + 4].strip()
                elif lines[index + 3].isupper():
                    name += " " + lines[index + 3].strip()
        value = self._l10n_mx_csf_value
        mexico = self.env.ref("base.mx")
        state = remove_accents(value(text, "Nombre de la Entidad Federativa")).lower()
        # The CSF has the long name of the state ("VERACRUZ DE IGNACIO DE LA
        # LLAVE"): take the longest state name it contains.
        states = mexico.state_ids.filtered(
            lambda rec: state and remove_accents(rec.name).lower() in state
        )
        return {
            "vat": vat,
            "name": name.strip(),
            "company_type": {12: "company", 13: "person"}.get(len(vat)),
            "zip": value(text, "Código Postal"),
            "street": " ".join(
                filter(
                    None,
                    [
                        value(text, "Tipo de Vialidad"),
                        value(text, "Nombre de Vialidad"),
                        value(text, "Número Exterior"),
                    ],
                )
            ),
            "street2": " ".join(
                filter(
                    None,
                    [
                        value(text, "Número Interior"),
                        value(text, "Nombre de la Colonia"),
                    ],
                )
            ),
            "city": value(text, "Nombre del Municipio o Demarcación Territorial"),
            "state_id": max(states, key=lambda rec: len(rec.name), default=states).id,
            "country_id": mexico.id,
        }
