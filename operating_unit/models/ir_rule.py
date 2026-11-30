# Copyright 2024 NSI-SA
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
        context = self.env.context
        ou_ids = self.env.user.operating_units().ids
        if "current_operating_unit_id" in context:
            ou_id = context["current_operating_unit_id"]
            if ou_id == "all":
                # Explicit "show all OUs" sentinel set by the OU switcher service
                ou_id = False
            elif ou_id not in ou_ids:
                # Reject malicious OU injection via RPC context
                ou_id = self.env.user.default_operating_unit_id.id
        else:
            ou_id = self.env.user.default_operating_unit_id.id
        # When a specific OU is active, restrict the visible set to that OU
        # only — mirrors the company switcher: selected OU determines which
        # records are visible, while ou_ids still represents all allowed OUs
        # for contexts where the full set is needed.
        effective_ou_ids = [ou_id] if ou_id else ou_ids
        res.update(
            {
                "operating_unit_ids": effective_ou_ids,
                "operating_unit_id": ou_id or False,
            }
        )
        return res
