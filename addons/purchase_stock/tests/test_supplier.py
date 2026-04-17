from odoo.addons.stock.tests.common import TestStockCommon


class TestSupplier(TestStockCommon):
    def test_display_name(self):
        supplier = self.env['product.supplierinfo'].create({
            'partner_id': self.partner_1.id,  # Julia Agrolait
            'price': 123.0,
            'min_qty': 345,
            'delay': 1,
            'product_uom_id': self.uom_dozen.id,
            'product_id': self.product_1.id,
        })

        self.assertEqual(supplier.display_name, 'Julia Agrolait (345.0 Dozens - $\xa0123.00)')
        self.assertEqual(supplier.with_context(use_simplified_supplier_name=True).display_name, 'Julia Agrolait')

    def test_effective_vendor(self):
        route = self.env['stock.route'].create({
            'name': 'Buy',
            'rule_ids': [
                (0, 0, {
                    'name': 'Buy',
                    'location_dest_id': self.stock_location.id,
                    'action': 'buy',
                    'picking_type_id': self.picking_type_in.id,
                }),
            ],
        })

        orderpoint = self.env['stock.warehouse.orderpoint'].create({
            'product_id': self.productA.id,
            'product_min_qty': 2,
            'product_max_qty': 4,
        })
        # The Buy route is not set on the product -> no effective vendor
        self.assertFalse(orderpoint.effective_vendor_id)

        self.productA.write({
            'route_ids': [(4, route.id)],
        })
        self.env.invalidate_all()
        # The route is set, but there is no supplier -> no effective vendor
        self.assertFalse(orderpoint.effective_vendor_id)

        self.env['product.supplierinfo'].create({
            'product_id': self.productA.id,
            'partner_id': self.partner_1.id,
            'min_qty': 10,
            'price': 50,
        })

        self.env.invalidate_all()
        # The route is set and there is a supplier -> effective vendor is available
        self.assertEqual(orderpoint.effective_vendor_id, self.partner_1)
        self.assertEqual(orderpoint.supplier_id_placeholder, 'Julia Agrolait (10.0 Units - $\xa050.00)')
        # The actual vendor remains empty
        self.assertFalse(orderpoint.supplier_id)

    def test_no_seller_sets_price_zero(self):
        # This test ensures that when the purchase quantity is lower than the vendor's minimum quantity, `_select_seller()`
        # does not return a seller. As a result, the purchase order line should receive a Zero price.
        product = self.env['product.product'].create({
            'name': 'Test Product',
        })

        seller = self.env['product.supplierinfo'].create({
            'partner_id': self.partner.id,
            'product_tmpl_id': product.product_tmpl_id.id,
            'min_qty': 100,
            'price': 50,
        })

        po = self.env['purchase.order'].create({
            'partner_id': self.partner.id,
        })

        line = self.env['purchase.order.line'].create({
            'order_id': po.id,
            'product_id': product.id,
            'product_qty': 1,
            'product_uom_id': product.uom_id.id,
            'price_unit': 0,
        })

        values = {
            'supplier': seller,
        }

        res = self.env['stock.rule']._update_purchase_order_line(
            product,
            1,
            product.uom_id,
            self.env.company,
            values,
            line
        )

        self.assertEqual(res['price_unit'], 0.0, "Price should be 0 when no suitable vendor is found")
