from odoo.addons.account.tests.test_account_move_tax_mode import TestDocumentTaxModeCommon
from odoo import Command
from odoo.tests import tagged


@tagged('post_install', '-at_install')
class TestPurchaseOrderTaxMode(TestDocumentTaxModeCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        cls.tax_10_override_include.write({'type_tax_use': 'purchase'})
        cls.tax_10_override_exclude.write({'type_tax_use': 'purchase'})
        cls.tax_10_default.write({'type_tax_use': 'purchase'})
        cls.tax_20_default.write({'type_tax_use': 'purchase'})

        cls.test_product_a.supplier_taxes_id = cls.tax_10_default
        cls.purchase_order_one_line_with_product = cls.env['purchase.order'].create([{
            'partner_id': cls.partner_a.id,
            'order_line': [
                Command.create({'product_id': cls.test_product_a.id}),
            ],
        }])

        cls.purchase_order_one_line_with_product_tax_incl_company = cls.env['purchase.order'].create([{
            'company_id': cls.company_tax_included.id,
            'partner_id': cls.partner_a.id,
            'order_line': [
                Command.create({'product_id': cls.test_product_b.id}),
            ],
        }])

    def test_purchase_order_tax_mode_change_with_product(self):
        purchase_order = self.purchase_order_one_line_with_product
        self._test_tax_mode_change_with_product(purchase_order, 'purchase_order')

    def test_purchase_order_tax_mode_change_with_product_with_tax_override_taxes_company_tax_excluded(self):
        purchase_order = self.purchase_order_one_line_with_product
        self._test_tax_mode_change_with_product_with_tax_override_taxes_company_tax_excluded(purchase_order, 'purchase_order')

    def test_purchase_order_tax_mode_change_with_product_with_tax_override_taxes_company_tax_included(self):
        purchase_order = self.purchase_order_one_line_with_product_tax_incl_company
        self._test_tax_mode_change_with_product_with_tax_override_taxes_company_tax_included(purchase_order, 'purchase_order')

    def test_purchase_order_tax_mode_change_with_product_with_mixed_taxes_company_tax_excluded(self):
        purchase_order = self.purchase_order_one_line_with_product
        self._test_tax_mode_change_with_product_with_mixed_taxes_company_tax_excluded(purchase_order, 'purchase_order')

    def test_purchase_order_tax_mode_change_with_product_with_mixed_taxes_company_tax_included(self):
        purchase_order = self.purchase_order_one_line_with_product_tax_incl_company
        self._test_tax_mode_change_with_product_with_mixed_taxes_company_tax_included(purchase_order, 'purchase_order')

    def test_purchase_order_tax_mode_change_manual_price_unit_with_product(self):
        purchase_order = self.purchase_order_one_line_with_product
        self._test_tax_mode_change_manual_price_unit_with_product(purchase_order, 'purchase_order')

    def test_purchase_order_test_tax_mode_change_uom_change_manual_price_unit_with_product(self):
        purchase_order = self.purchase_order_one_line_with_product
        self._test_tax_mode_change_uom_change_manual_price_unit_with_product(purchase_order, 'purchase_order')

    def test_purchase_order_tax_mode_change_add_tax_manual_price_unit_with_product(self):
        purchase_order = self.purchase_order_one_line_with_product
        self._test_tax_mode_change_add_tax_manual_price_unit_with_product(purchase_order, 'purchase_order')

    def test_purchase_order_tax_mode_change_with_fpos_manual_price_unit_with_product(self):
        ''' Testing the document tax mode change with a fiscal position affecting the tax,
        with and without the price unit being manually changed after adding a product'''
        purchase_order = self.purchase_order_one_line_with_product
        line = purchase_order.order_line

        # Check initial document values
        self.assertEqual(purchase_order.document_tax_mode, 'tax_excluded')
        self.assertEqual(line.tax_ids, self.tax_10_default)
        document_expected_values = [{
            'amount_tax': 100,
            'amount_untaxed': 1000,
            'amount_total': 1100,
        }]
        self.assertEqual(line.price_unit, 1000)
        self.assertRecordValues(purchase_order, document_expected_values)

        # Mapping the 20% default tax as the other fiscal position equivalent of the 10% default tax
        self.tax_20_default.update({
            'fiscal_position_ids': self.fpos_id,
            'original_tax_ids': self.tax_10_default,
        })
        # Changing the fiscal position by setting a customer with the equivalent fiscal position of the above tax
        purchase_order.partner_id = self.fpos_partner_id
        # Clicking on 'Update Taxes and Accounts'
        purchase_order.action_update_taxes()

        # Check initial document values
        self.assertEqual(purchase_order.document_tax_mode, 'tax_excluded')
        self.assertEqual(line.tax_ids, self.tax_20_default)
        document_expected_values = [{
            'amount_tax': 200,
            'amount_untaxed': 1000,
            'amount_total': 1200,
        }]
        self.assertEqual(line.price_unit, 1000)
        self.assertRecordValues(purchase_order, document_expected_values)

        # Changing the tax mode should only change the price unit in this case
        purchase_order.document_tax_mode = 'tax_included'
        self.assertEqual(line.price_unit, 1200)
        self.assertRecordValues(purchase_order, document_expected_values)

        # Even if the price_unit is manually changed,
        # switching the tax mode will reset the values of the taxes to the ones on the product
        line.price_unit = 2400
        document_expected_values = [{
            'amount_tax': 400,
            'amount_untaxed': 2000,
            'amount_total': 2400,
        }]
        self.assertRecordValues(purchase_order, document_expected_values)

        # Changing the tax mode should only change the price unit in this case
        purchase_order.document_tax_mode = 'tax_excluded'
        self.assertEqual(line.price_unit, 2000)
        self.assertRecordValues(purchase_order, document_expected_values)
