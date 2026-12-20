# Copyright 2026 CIT-Services <https://cit-services.eu/>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html).

from odoo import api, models


class ResUsers(models.Model):
    _inherit = "res.users"

    @api.model
    def _get_default_operating_unit(self, uid2=False):
        ou = super()._get_default_operating_unit(uid2=uid2)
        if "current_operating_unit_id" in self.env.context:
            session_ou_id = self.env.context["current_operating_unit_id"]
            # set selected OU except when malicious OU injection via RPC context
            if session_ou_id in self.env.user.operating_unit_ids.ids:
                ou = self.env["operating.unit"].browse(session_ou_id)
        return ou
