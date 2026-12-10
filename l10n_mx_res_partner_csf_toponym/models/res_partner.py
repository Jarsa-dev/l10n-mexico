# Copyright 2026 Jarsa
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import re
from functools import partial

from odoo import api, models


class ResPartner(models.Model):
    _inherit = "res.partner"

    @api.model
    def _l10n_mx_csf_address_fields(self):
        return super()._l10n_mx_csf_address_fields() + [
            "street_name",
            "street_number",
            "street_number2",
        ]

    @api.model
    def _l10n_mx_csf_prepare_values(self, text):
        """Take the ZIP location of the postal code of the CSF from the catalog: it
        fills the zip, city, state, country, colony, colony code and locality, so the
        street2 is left empty. Among the locations of the postal code, the one of the
        colony of the CSF is taken, else the one whose colony is in the street or the
        locality of the CSF, else the first one of its municipality: the CFDI only
        needs the postal code and the user can change the colony. Without a location
        for the postal code, the address of the CSF is kept."""
        vals = super()._l10n_mx_csf_prepare_values(text)
        normalize = self._l10n_mx_csf_normalize
        value = partial(self._l10n_mx_csf_value, text)
        # The address form of Mexico has the parts of the street, after the street:
        # setting it splits it again into its parts.
        vals.update(
            street_name=" ".join(
                filter(None, [value("Tipo de Vialidad"), value("Nombre de Vialidad")])
            ),
            street_number=value("Número Exterior"),
            street_number2=value("Número Interior"),
        )
        zips = self.env["res.city.zip"].search(
            [
                ("name", "=", vals["zip"]),
                ("city_id.country_id", "=", vals["country_id"]),
            ]
        )
        if len(zips) > 1:
            colony = normalize(vals["street2"])
            street = normalize(
                " ".join(
                    [
                        value("Nombre de Vialidad"),
                        value("Nombre de la Localidad"),
                    ]
                )
            )
            zips = (
                zips.filtered(
                    lambda rec: colony and normalize(rec.l10n_mx_edi_colony) == colony
                )
                or zips.filtered(
                    lambda rec: rec.l10n_mx_edi_colony
                    and re.search(
                        rf"\b{re.escape(normalize(rec.l10n_mx_edi_colony))}\b", street
                    )
                )
                or zips
            )
            city = normalize(vals["city"])
            zips = (
                zips.filtered(lambda rec: normalize(rec.city_id.name) == city) or zips
            )[:1]
        if not zips:
            # Drop the location of a contact that reloads its CSF.
            vals.update(
                zip_id=False,
                l10n_mx_edi_colony=False,
                l10n_mx_edi_colony_code=False,
                l10n_mx_edi_locality_id=False,
            )
            return vals
        for field in ("zip", "city", "state_id", "country_id"):
            vals.pop(field)
        vals.update(zip_id=zips.id, street2=False)
        return vals
