# Copyright 2016-19 ForgeFlow S.L.
#   (http://www.forgeflow.com)
# Copyright 2016-17 Serpent Consulting Services Pvt. Ltd.
#   (<http://www.serpentcs.com>)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html).

from odoo.fields import Command

from odoo.addons.operating_unit.tests.common import OperatingUnitCommon


class TestHrVersionOperatingUnit(OperatingUnitCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.hr_version_model = cls.env["hr.version"]
        cls.hr_employee_model = cls.env["hr.employee"]
        cls.grp_hr_manager = cls.env.ref("hr.group_hr_manager")
        cls.user1.write(
            {
                "group_ids": [Command.link(cls.grp_hr_manager.id)],
                "operating_unit_ids": [Command.link(cls.b2c.id)],
            }
        )
        cls.user2.write({"group_ids": [Command.link(cls.grp_hr_manager.id)]})
        cls.emp1 = cls._create_hr_employee(cls.user1, "Employee 1", cls.ou1)
        cls.emp2 = cls._create_hr_employee(cls.user2, "Employee 2", cls.b2c)

    @classmethod
    def _create_hr_employee(cls, user, name, operating_unit):
        """Creates an employee with its first version in the given OU."""
        return cls.hr_employee_model.with_user(user).create(
            {
                "name": name,
                "operating_unit_id": operating_unit.id,
                "wage": 10000,
            }
        )

    def test_hr_version_ou(self):
        """The version of an employee keeps the operating unit"""
        self.assertEqual(self.emp1.version_id.operating_unit_id, self.ou1)
        self.assertEqual(self.emp2.version_id.operating_unit_id, self.b2c)

    def test_hr_version_default_ou(self):
        """A new version gets the default operating unit of the user"""
        self.user2.default_operating_unit_id = self.b2c
        employee = self.hr_employee_model.with_user(self.user2).create(
            {"name": "Employee 3"}
        )
        self.assertEqual(employee.version_id.operating_unit_id, self.b2c)

    def test_hr_version_security(self):
        """User 2 is only assigned to Operating Unit B2C, and cannot
        access the employee records of the Main Operating Unit."""
        record = self.hr_version_model.with_user(self.user2).search(
            [
                ("id", "=", self.emp1.version_id.id),
                ("operating_unit_id", "=", self.ou1.id),
            ]
        )
        self.assertFalse(record, f"User 2 should not have access to OU {self.ou1.name}")
        record = self.hr_version_model.with_user(self.user1).search(
            [("id", "in", (self.emp1 | self.emp2).version_id.ids)]
        )
        self.assertEqual(record, (self.emp1 | self.emp2).version_id)
