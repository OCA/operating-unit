# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo.fields import Command

from odoo.addons.operating_unit.tests.common import OperatingUnitCommon


class TestMisBuilderOperatingUnit(OperatingUnitCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user2.group_ids = [Command.link(cls.env.ref("base.group_user").id)]
        report = cls.env["mis.report"].create({"name": "Test report"})
        cls.instance = cls.env["mis.report.instance"].create(
            {"name": "Test instance", "report_id": report.id}
        )
        cls.period = cls.env["mis.report.instance.period"].create(
            {
                "name": "Period",
                "report_instance_id": cls.instance.id,
                "type": "d",
                "duration": 1,
            }
        )

    def test_filter_period_operating_units(self):
        self.period.operating_unit_ids = self.b2c
        self.assertIn(
            ("operating_unit_id", "in", self.b2c.ids),
            self.period._get_additional_move_line_filter(),
        )

    def test_filter_instance_operating_units(self):
        self.instance.operating_unit_ids = self.b2b
        self.assertIn(
            ("operating_unit_id", "in", self.b2b.ids),
            self.period._get_additional_move_line_filter(),
        )

    def test_filter_no_operating_unit(self):
        self.period.operating_unit_ids = self.b2c
        self.period.has_no_operating_unit = True
        self.period.onchange_has_no_operating_unit()
        self.assertFalse(self.period.operating_unit_ids)
        self.assertIn(
            ("operating_unit_id", "=", False),
            self.period._get_additional_move_line_filter(),
        )

    def test_security(self):
        self.instance.operating_unit_ids = self.ou1
        instances = (
            self.env["mis.report.instance"]
            .with_user(self.user2)
            .search([("id", "=", self.instance.id)])
        )
        self.assertFalse(instances)
