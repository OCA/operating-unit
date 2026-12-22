# Copyright 2016-19 ForgeFlow S.L.
#   (http://www.forgeflow.com)
# Copyright 2016-17 Serpent Consulting Services Pvt. Ltd.
#   (<http://www.serpentcs.com>)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html).

from odoo import fields, models


class HrVersion(models.Model):
    _inherit = "hr.version"

    operating_unit_id = fields.Many2one(
        "operating.unit",
        default=lambda self: self.env["res.users"]._get_default_operating_unit(),
        domain=lambda self: [("id", "in", self.env.user.operating_unit_ids.ids)],
        tracking=True,
    )
