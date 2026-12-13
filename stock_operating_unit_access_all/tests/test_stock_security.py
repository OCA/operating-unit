# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo.fields import Command
from odoo.tests import tagged

from odoo.addons.operating_unit.tests.common import OperatingUnitCommon


@tagged("post_install", "-at_install")
class TestStockAccessAll(OperatingUnitCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user2.write(
            {"group_ids": [Command.link(cls.env.ref("stock.group_stock_user").id)]}
        )
        cls.warehouses = cls.env["stock.warehouse"].create(
            [
                {
                    "name": f"{ou.name} warehouse",
                    "code": code,
                    "company_id": cls.company.id,
                    "operating_unit_id": ou.id,
                }
                for ou, code in ((cls.b2c, "B2CT"), (cls.b2b, "B2BT"))
            ]
        )
        for warehouse in cls.warehouses:
            warehouse.lot_stock_id.operating_unit_id = warehouse.operating_unit_id
        product = cls.env["product.product"].create(
            {"name": "Stock access test", "is_storable": True}
        )
        supplier = cls.env.ref("stock.stock_location_suppliers")
        cls.pickings = cls.env["stock.picking"]
        cls.moves = cls.env["stock.move"]
        cls.move_lines = cls.env["stock.move.line"]
        cls.quants = cls.env["stock.quant"]
        for warehouse in cls.warehouses:
            location = warehouse.lot_stock_id
            picking = cls.env["stock.picking"].create(
                {
                    "picking_type_id": warehouse.in_type_id.id,
                    "location_id": supplier.id,
                    "location_dest_id": location.id,
                }
            )
            move = cls.env["stock.move"].create(
                {
                    "product_id": product.id,
                    "product_uom_qty": 1,
                    "product_uom": product.uom_id.id,
                    "picking_id": picking.id,
                    "location_id": supplier.id,
                    "location_dest_id": location.id,
                }
            )
            line = cls.env["stock.move.line"].create(
                {
                    "move_id": move.id,
                    "picking_id": picking.id,
                    "product_id": product.id,
                    "location_id": supplier.id,
                    "location_dest_id": location.id,
                }
            )
            quant = cls.env["stock.quant"].create(
                {"product_id": product.id, "location_id": location.id, "quantity": 1}
            )
            cls.pickings |= picking
            cls.moves |= move
            cls.move_lines |= line
            cls.quants |= quant

    def test_stock_access_with_and_without_group(self):
        recordsets = (
            self.warehouses,
            self.warehouses.mapped("lot_stock_id"),
            self.warehouses.mapped("in_type_id"),
            self.pickings,
            self.moves,
            self.move_lines,
            self.quants,
        )
        for records in recordsets:
            with self.subTest(model=records._name, group=False):
                visible = records.with_user(self.user2).search(
                    [("id", "in", records.ids)]
                )
                self.assertEqual(visible, records[:1].with_user(self.user2))

        self.user2.group_ids = [
            Command.link(
                self.env.ref("stock_operating_unit_access_all.group_all_ou_stock").id
            )
        ]
        for records in recordsets:
            with self.subTest(model=records._name, group=True):
                visible = records.with_user(self.user2).search(
                    [("id", "in", records.ids)]
                )
                self.assertEqual(set(visible.ids), set(records.ids))
        self.assertEqual(self.user2.operating_unit_ids, self.b2c)
        self.user2.group_ids = [
            Command.unlink(
                self.env.ref("stock_operating_unit_access_all.group_all_ou_stock").id
            )
        ]
        for records in recordsets:
            with self.subTest(model=records._name, group="removed"):
                visible = records.with_user(self.user2).search(
                    [("id", "in", records.ids)]
                )
                self.assertEqual(visible, records[:1].with_user(self.user2))

    def test_picking_type_rule_without_picking_operating_unit(self):
        picking = self.pickings[1]
        picking.operating_unit_id = False
        self.assertFalse(
            picking.with_user(self.user2).search([("id", "=", picking.id)])
        )
        self.user2.group_ids = [
            Command.link(
                self.env.ref("stock_operating_unit_access_all.group_all_ou_stock").id
            )
        ]
        self.assertTrue(picking.with_user(self.user2).search([("id", "=", picking.id)]))

    def test_group_does_not_bypass_company_rule(self):
        warehouse = self.env["stock.warehouse"].create(
            {
                "name": "Other company warehouse",
                "code": "OTHER",
                "company_id": self.company_2.id,
                "operating_unit_id": False,
            }
        )
        self.user2.group_ids = [
            Command.link(
                self.env.ref("stock_operating_unit_access_all.group_all_ou_stock").id
            )
        ]
        self.assertFalse(
            warehouse.with_user(self.user2).search([("id", "=", warehouse.id)])
        )
