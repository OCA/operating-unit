# Copyright 2016-19 ForgeFlow S.L.
# Copyright 2016-19 Serpent Consulting Services Pvt. Ltd.
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html).

from odoo.exceptions import ValidationError
from odoo.fields import Command
from odoo.tests import tagged

from odoo.addons.hr_expense.tests.common import TestExpenseCommon


@tagged("post_install", "-at_install")
class TestHrExpenseOperatingUnit(TestExpenseCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.company_data["company"]
        cls.ou1 = cls._create_ou("OU1")
        cls.ou2 = cls._create_ou("OU2")
        cls.user_ou2 = cls.env["res.users"].create(
            {
                "name": "OU2 expense manager",
                "login": "ou2_expense_manager",
                "company_id": cls.company.id,
                "company_ids": [Command.set(cls.company.ids)],
                "operating_unit_ids": [Command.set(cls.ou2.ids)],
                "group_ids": [
                    Command.set(
                        [
                            cls.env.ref("base.group_user").id,
                            cls.env.ref("hr_expense.group_hr_expense_manager").id,
                        ]
                    )
                ],
            }
        )

    @classmethod
    def _create_ou(cls, name):
        return (
            cls.env["operating.unit"]
            .sudo()
            .create(
                {
                    "name": name,
                    "code": name,
                    "partner_id": cls.company.partner_id.id,
                    "company_id": cls.company.id,
                }
            )
        )

    def _approve(self, expenses):
        expenses.action_submit()
        expenses.action_approve()

    def test_security(self):
        expenses = self.create_expenses(
            [{"operating_unit_id": self.ou1.id}, {"operating_unit_id": self.ou2.id}]
        )
        visible = (
            self.env["hr.expense"]
            .with_user(self.user_ou2)
            .search([("id", "in", expenses.ids)])
        )
        self.assertEqual(visible.operating_unit_id, self.ou2)
        self.assertEqual(len(visible), 1)

    def test_employee_paid_one_receipt_per_ou(self):
        expenses = self.create_expenses(
            [
                {"operating_unit_id": self.ou1.id, "total_amount_currency": 100},
                {"operating_unit_id": self.ou2.id, "total_amount_currency": 200},
                {"operating_unit_id": self.ou2.id, "total_amount_currency": 300},
            ]
        )
        self._approve(expenses)
        self.post_expenses_with_wizard(expenses)
        moves = expenses.account_move_id
        self.assertEqual(len(moves), 2)
        for move in moves:
            self.assertEqual(move.expense_ids.operating_unit_id, move.operating_unit_id)
            self.assertEqual(move.line_ids.operating_unit_id, move.operating_unit_id)

    def test_company_paid(self):
        expense = self.create_expenses(
            {"operating_unit_id": self.ou1.id, "payment_mode": "company_account"}
        )
        self._approve(expense)
        self.post_expenses_with_wizard(expense)
        self.assertEqual(expense.account_move_id.operating_unit_id, self.ou1)
        self.assertEqual(expense.account_move_id.line_ids.operating_unit_id, self.ou1)

    def test_constrains_error(self):
        with self.assertRaises(ValidationError):
            self.create_expenses(
                {
                    "operating_unit_id": self.ou1.id,
                    "company_id": self.company_data_2["company"].id,
                }
            )
        expense = self.create_expenses({"operating_unit_id": False})
        with self.assertRaises(ValidationError):
            expense.action_submit()
