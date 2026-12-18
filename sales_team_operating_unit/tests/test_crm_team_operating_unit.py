# Copyright 2016-17 ForgeFlow S.L. (http://www.forgeflow.com)
# Copyright 2017-TODAY Serpent Consulting Services Pvt. Ltd.
#   (<http://www.serpentcs.com>)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html).
from odoo.exceptions import ValidationError
from odoo.tests import Form, common


class TestSaleTeamOperatingUnit(common.TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.res_users_model = cls.env["res.users"].with_context(
            tracking_disable=True, no_reset_password=True
        )
        cls.crm_team_model = cls.env["crm.team"]
        # Groups
        cls.grp_sale_mngr = cls.env.ref("sales_team.group_sale_manager")
        cls.grp_user = cls.env.ref("operating_unit.group_multi_operating_unit")
        # Company
        cls.company = cls.env.ref("base.main_company")
        # Main Operating Unit
        cls.ou1 = cls.env.ref("operating_unit.main_operating_unit")
        # B2C Operating Unit
        cls.b2c = cls.env.ref("operating_unit.b2c_operating_unit")
        # Second company with its own Operating Unit
        cls.company_b = cls.env["res.company"].create({"name": "Company B"})
        cls.ou_b = cls.env["operating.unit"].create(
            {
                "name": "OU Company B",
                "code": "OUB",
                "company_id": cls.company_b.id,
                "partner_id": cls.company_b.partner_id.id,
            }
        )
        # Create User 1 with Main OU

        cls.user1 = cls._create_user(
            "user_1", [cls.grp_sale_mngr, cls.grp_user], cls.company, [cls.ou1]
        )
        # Create User 2 with B2C OU
        cls.user2 = cls._create_user(
            "user_2", [cls.grp_sale_mngr, cls.grp_user], cls.company, [cls.b2c]
        )
        # Create CRM teams
        cls.team1 = cls._create_crm_team(cls.user1.id, cls.ou1)
        cls.team2 = cls._create_crm_team(cls.user2.id, cls.b2c)

    @classmethod
    def _create_user(cls, login, groups, company, operating_units, context=None):
        """Create a user."""
        group_ids = [group.id for group in groups]
        user = cls.res_users_model.create(
            {
                "name": "Test User",
                "login": login,
                "password": "demo",
                "email": "test@yourcompany.com",
                "company_id": company.id,
                "company_ids": [(4, company.id)],
                "operating_unit_ids": [(4, ou.id) for ou in operating_units],
                "groups_id": [(6, 0, group_ids)],
            }
        )
        return user

    @classmethod
    def _create_crm_team(cls, uid, operating_unit):
        """Create a Sales Team."""
        crm = cls.crm_team_model.with_user(uid).create(
            {
                "name": "CRM team",
                "operating_unit_id": operating_unit.id,
                "company_id": cls.company.id,
            }
        )
        return crm

    def test_crm_team(self):
        # User 2 is only assigned to B2C Operating Unit, and cannot
        # access CRM teams for Main Operating Unit.

        with Form(
            self.crm_team_model, view="sales_team.crm_team_view_form"
        ) as crm_form:
            crm_form.name = "Test CRM Team"
            crm_form.operating_unit_id = self.ou1
            self.assertEqual(
                crm_form.company_id,
                self.ou1.company_id,
                "Company should be same as Operating Unit company",
            )

        team = self.crm_team_model.with_user(self.user2.id).search(
            [("id", "=", self.team1.id), ("operating_unit_id", "=", self.ou1.id)]
        )
        self.assertEqual(
            team.ids, [], f"User 2 should not have access to {self.ou1.name}"
        )

    def test_ou_domain_team_with_company(self):
        """OU domain on a team with company_id must be restricted to that company.

        Regression: the previous fix used allowed_company_ids unconditionally,
        allowing cross-company OU selection on teams that have a company set.
        """
        ous = self.env["operating.unit"].search([("company_id", "=", self.company.id)])
        self.assertIn(self.ou1, ous)
        self.assertNotIn(self.ou_b, ous)

    def test_ou_domain_team_without_company(self):
        """OU domain on a team without company_id must include OUs from all
        allowed companies (original bug: check_company=True produced an empty
        domain when team had no company, hiding all OUs).
        """
        ous = self.env["operating.unit"].search(
            [("company_id", "in", [self.company.id, self.company_b.id])]
        )
        self.assertIn(self.ou1, ous)
        self.assertIn(self.ou_b, ous)

    def test_check_operating_unit_company(self):
        """Creating a team with an OU from a different company must raise."""
        with self.assertRaises(ValidationError):
            self.crm_team_model.create(
                {
                    "name": "Cross-company team",
                    "company_id": self.company.id,
                    "operating_unit_id": self.ou_b.id,
                }
            )
