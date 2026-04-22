from odoo.addons.account.tests.test_account_move_tax_mode import TestDocumentTaxModeCommon
from odoo.tests import tagged


@tagged('post_install', '-at_install')
class TestSaleOrderTaxMode(TestDocumentTaxModeCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        cls.env.user.group_ids |= cls.env.ref('sales_team.group_sale_salesman')
        cls.sale_order_one_line_with_product = cls._create_sale_order_one_line(
            product_id=cls.test_product_a,
            company_id=cls.env.company.id,
            confirm=False,
        )
        cls.sale_order_one_line_with_product_tax_incl_company = cls._create_sale_order_one_line(
            product_id=cls.test_product_b,
            company_id=cls.company_tax_included,
            confirm=False,
        )

    def test_sale_order_tax_mode_change_with_product(self):
        sale_order = self.sale_order_one_line_with_product
        self._test_tax_mode_change_with_product(sale_order, 'sale_order')

    def test_sale_order_tax_mode_change_with_product_with_tax_override_taxes_company_tax_excluded(self):
        sale_order = self.sale_order_one_line_with_product
        self._test_tax_mode_change_with_product_with_tax_override_taxes_company_tax_excluded(sale_order, 'sale_order')

    def test_sale_order_tax_mode_change_with_product_with_tax_override_taxes_company_tax_included(self):
        sale_order = self.sale_order_one_line_with_product_tax_incl_company
        self._test_tax_mode_change_with_product_with_tax_override_taxes_company_tax_included(sale_order, 'sale_order')

    def test_sale_order_tax_mode_change_with_product_with_mixed_taxes_company_tax_excluded(self):
        sale_order = self.sale_order_one_line_with_product
        self._test_tax_mode_change_with_product_with_mixed_taxes_company_tax_excluded(sale_order, 'sale_order')

    def test_sale_order_tax_mode_change_with_product_with_mixed_taxes_company_tax_included(self):
        sale_order = self.sale_order_one_line_with_product_tax_incl_company
        self._test_tax_mode_change_with_product_with_mixed_taxes_company_tax_included(sale_order, 'sale_order')

    def test_sale_order_tax_mode_change_manual_price_unit_with_product(self):
        sale_order = self.sale_order_one_line_with_product
        self._test_tax_mode_change_manual_price_unit_with_product(sale_order, 'sale_order')

    def test_sale_order_test_tax_mode_change_uom_change_manual_price_unit_with_product(self):
        sale_order = self.sale_order_one_line_with_product
        self._test_tax_mode_change_uom_change_manual_price_unit_with_product(sale_order, 'sale_order')

    def test_sale_order_tax_mode_change_add_tax_manual_price_unit_with_product(self):
        sale_order = self.sale_order_one_line_with_product
        self._test_tax_mode_change_add_tax_manual_price_unit_with_product(sale_order, 'sale_order')

    def test_sale_order_tax_mode_change_with_fpos_manual_price_unit_with_product(self):
        ''' Testing the document tax mode change with a fiscal position affecting the tax,
        with and without the price unit being manually changed after adding a product'''
        sale_order = self.sale_order_one_line_with_product
        line = sale_order.order_line

        # Check initial document values
        self.assertEqual(sale_order.document_tax_mode, 'tax_excluded')
        self.assertEqual(line.tax_ids, self.tax_10_default)
        document_expected_values = [{
            'amount_tax': 100,
            'amount_untaxed': 1000,
            'amount_total': 1100,
        }]
        self.assertEqual(line.price_unit, 1000)
        self.assertRecordValues(sale_order, document_expected_values)

        # Mapping the 20% default tax as the other fiscal position equivalent of the 10% default tax
        self.tax_20_default.update({
            'fiscal_position_ids': self.fpos_id,
            'original_tax_ids': self.tax_10_default,
        })
        # Changing the fiscal position by setting a customer with the equivalent fiscal position of the above tax
        sale_order.partner_id = self.fpos_partner_id
        # Clicking on 'Update Taxes and Accounts'
        sale_order.action_update_taxes()

        # Check initial document values
        self.assertEqual(sale_order.document_tax_mode, 'tax_excluded')
        self.assertEqual(line.tax_ids, self.tax_20_default)
        document_expected_values = [{
            'amount_tax': 200,
            'amount_untaxed': 1000,
            'amount_total': 1200,
        }]
        self.assertEqual(line.price_unit, 1000)
        self.assertRecordValues(sale_order, document_expected_values)

        # Changing the tax mode should only change the price unit in this case
        sale_order.document_tax_mode = 'tax_included'
        self.assertEqual(line.price_unit, 1200)
        self.assertRecordValues(sale_order, document_expected_values)

        # Even if the price_unit is manually changed,
        # switching the tax mode will reset the values of the taxes to the ones on the product
        line.price_unit = 2400
        document_expected_values = [{
            'amount_tax': 400,
            'amount_untaxed': 2000,
            'amount_total': 2400,
        }]
        self.assertRecordValues(sale_order, document_expected_values)

        # Changing the tax mode should only change the price unit in this case
        sale_order.document_tax_mode = 'tax_excluded'
        self.assertEqual(line.price_unit, 2000)
        self.assertRecordValues(sale_order, document_expected_values)
