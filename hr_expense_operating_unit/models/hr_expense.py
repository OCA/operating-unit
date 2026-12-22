# Copyright 2016-19 ForgeFlow S.L.
# Copyright 2016-19 Serpent Consulting Services Pvt. Ltd.
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html).).

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class HrExpense(models.Model):
    _inherit = "hr.expense"

    operating_unit_id = fields.Many2one(
        comodel_name="operating.unit",
        default=lambda self: self.env["res.users"]._get_default_operating_unit(),
    )

    @api.constrains("operating_unit_id", "company_id")
    def _check_company_operating_unit(self):
        for rec in self:
            if (
                rec.company_id
                and rec.operating_unit_id
                and rec.company_id != rec.operating_unit_id.company_id
            ):
                raise ValidationError(
                    self.env._(
                        "Configuration error. The Company in "
                        "the Expense and in the Operating "
                        "Unit must be the same."
                    )
                )

    def action_submit(self):
        if any(not expense.operating_unit_id for expense in self):
            raise ValidationError(
                self.env._("You cannot submit Expenses with no Operating Unit.")
            )
        return super().action_submit()

    def _prepare_receipts_vals(self):
        # One receipt per operating unit, as all the lines of a journal entry
        # must share its operating unit.
        vals_list = []
        for expenses in self.grouped("operating_unit_id").values():
            vals_list += super(HrExpense, expenses)._prepare_receipts_vals()
        return vals_list

    def _prepare_move_vals(self):
        move_vals = super()._prepare_move_vals()
        move_vals["operating_unit_id"] = self.operating_unit_id[:1].id
        return move_vals

    def _prepare_move_lines_vals(self):
        vals = super()._prepare_move_lines_vals()
        vals["operating_unit_id"] = self.operating_unit_id.id
        return vals
