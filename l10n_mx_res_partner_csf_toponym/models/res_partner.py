# Copyright 2026 Jarsa
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import api, models
from odoo.tools import remove_accents


class ResPartner(models.Model):
    _inherit = "res.partner"

    @api.model
    def _l10n_mx_csf_prepare_values(self, text):
        """Take the ZIP location of the CSF (postal code and colony) from the
        catalog: it fills the zip, city, state, country, colony, colony code and
        locality, so the street2 keeps only the interior number. When the colony
        does not match and the postal code has several locations, the values of
        the CSF are kept, without ZIP location, for the user to choose it."""
        vals = super()._l10n_mx_csf_prepare_values(text)
        zips = self.env["res.city.zip"].search(
            [
                ("name", "=", vals["zip"]),
                ("city_id.country_id", "=", vals["country_id"]),
            ]
        )
        if len(zips) > 1:
            colony = remove_accents(
                self._l10n_mx_csf_value(text, "Nombre de la Colonia")
            ).lower()
            zips = zips.filtered(
                lambda rec: remove_accents(rec.l10n_mx_edi_colony or "").lower()
                == colony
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
        vals.update(
            zip_id=zips.id,
            street2=self._l10n_mx_csf_value(text, "Número Interior"),
        )
        return vals
