# Copyright 2026 CIT-Services <https://cit-services.eu/>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html).

from odoo import api, models


class IrRule(models.Model):
    _inherit = "ir.rule"

    @api.model
    def _compute_domain_keys(self):
        return super()._compute_domain_keys() + ["current_operating_unit_id"]

    @api.model
    def _eval_context(self):
        res = super()._eval_context()
        if "current_operating_unit_id" in self.env.context:
            session_ou_id = self.env.context["current_operating_unit_id"]
            if session_ou_id == "all":
                # Explicit "show all OUs" sentinel set by the OU switcher service
                res["operating_unit_id"] = False
            elif session_ou_id and session_ou_id in res["operating_unit_ids"]:
                # set selected OU except when malicious OU injection via RPC context
                res["operating_unit_ids"] = [session_ou_id]
                res["operating_unit_id"] = session_ou_id
        return res
