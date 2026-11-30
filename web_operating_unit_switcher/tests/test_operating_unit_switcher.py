# Copyright (C) 2026 CIT-Services <https://cit-services.eu/>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.tests import tagged

from odoo.addons.operating_unit.tests.common import OperatingUnitCommon


@tagged("-at_install", "post_install")
class TestOperatingUnitSwitcher(OperatingUnitCommon):
    @classmethod
    def setUpClass(cls):
        """
        Add extra user with two OUs for sentinel and RPC injection tests.
        ou1 is intentionally not assigned and serves as the injection target.
        """
        super().setUpClass()
        cls.user3 = cls._create_user(
            "user_ou_ctx", cls.grp_ou_multi, cls.company, cls.b2c | cls.b2b
        )
        cls.user3.default_operating_unit_id = cls.b2c

    def test_get_default_operating_unit_from_context(self):
        """
        Verify that current_operating_unit_id in context overrides
        the user's default operating unit.
        """
        result = self.res_users_model.with_context(
            current_operating_unit_id=self.b2c.id
        )._get_default_operating_unit()
        self.assertEqual(result, self.b2c)

    def test_eval_context_with_operating_unit(self):
        """
        Test ir.rule._eval_context() with current_operating_unit_id in context.
        """
        ctx = (
            self.env["ir.rule"]
            .with_context(current_operating_unit_id=self.b2c.id)
            ._eval_context()
        )
        self.assertEqual(ctx["operating_unit_id"], self.b2c.id)
        self.assertEqual(ctx["operating_unit_ids"], [self.b2c.id])

    def test_eval_context_all_sentinel(self):
        """
        'all' sentinel clears the OU filter — user sees all his allowed OUs
        """
        ctx = (
            self.env["ir.rule"]
            .with_user(self.user3)
            .with_context(current_operating_unit_id="all")
            ._eval_context()
        )
        self.assertFalse(ctx["operating_unit_id"])
        self.assertEqual(
            sorted(ctx["operating_unit_ids"]),
            sorted((self.b2c | self.b2b).ids),
        )

    def test_eval_context_injection_guard(self):
        """
        An OU the user cannot access is rejected; default OU is used instead.
        """
        ctx = (
            self.env["ir.rule"]
            .with_user(self.user3)
            .with_context(current_operating_unit_id=self.ou1.id)
            ._eval_context()
        )
        self.assertEqual(ctx["operating_unit_id"], self.b2c.id)
        self.assertEqual(ctx["operating_unit_ids"], [self.b2c.id])

    def test_eval_context_key_absent_with_default(self):
        """
        No context key → default_operating_unit_id is used as the active OU.
        """
        ctx = self.env["ir.rule"].with_user(self.user3)._eval_context()
        self.assertEqual(ctx["operating_unit_id"], self.b2c.id)
        self.assertEqual(ctx["operating_unit_ids"], [self.b2c.id])

    def test_eval_context_key_absent_no_default(self):
        """
        No context key, user with no default OU → user sees all their assigned OUs.
        """
        self.user3.default_operating_unit_id = False
        ctx = self.env["ir.rule"].with_user(self.user3)._eval_context()
        self.assertFalse(ctx["operating_unit_id"])
        self.assertEqual(
            sorted(ctx["operating_unit_ids"]),
            sorted((self.b2c | self.b2b).ids),
        )
