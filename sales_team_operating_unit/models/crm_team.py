# Copyright 2016-17 ForgeFlow S.L. (http://www.forgeflow.com)
# Copyright 2017-TODAY Serpent Consulting Services Pvt. Ltd.
#   (<http://www.serpentcs.com>)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html).
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class CrmTeam(models.Model):
    _inherit = "crm.team"

    operating_unit_id = fields.Many2one(
        "operating.unit",
        default=lambda self: self.env["res.users"]._get_default_operating_unit(),
        domain=(
            "[('company_id', '=', company_id)]"
            " if company_id"
            " else [('company_id', 'in', allowed_company_ids)]"
        ),
    )

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        if res.get("operating_unit_id"):
            operating_unit = self.env["operating.unit"].browse(res["operating_unit_id"])
            res["company_id"] = operating_unit.company_id.id
        return res

    @api.constrains("company_id", "operating_unit_id")
    def _check_operating_unit_company(self):
        for team in self:
            if (
                team.company_id
                and team.operating_unit_id
                and team.operating_unit_id.company_id != team.company_id
            ):
                raise ValidationError(
                    _(
                        "The operating unit %(ou)s does not belong to "
                        "company %(company)s.",
                        ou=team.operating_unit_id.display_name,
                        company=team.company_id.display_name,
                    )
                )
