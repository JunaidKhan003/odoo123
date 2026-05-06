# Part of Odoo. See LICENSE file for full copyright and licensing details.
from odoo import models


class AccountEdiXmlPint_Ae(models.AbstractModel):
    _name = 'account.edi.xml.pint_ae'
    _inherit = ["account.edi.xml.ubl_bis3"]
    _description = "UAE implementation of Peppol International (PINT) model for Billing"
    """
    Pint is a standard for International Billing from Peppol. It is based on Peppol BIS Billing 3.
    It serves as a base for per-country specialization, while keeping a standard core for data being used
    across countries. This is not meant to be used directly, but rather to be extended by country-specific modules.

    The AE PINT format is the United Arab Emirates implementation of PINT.

    * PINT Official documentation: https://docs.peppol.eu/poac/pint/pint/
    * PINT AE Official documentation: https://docs.peppol.eu/poac/ae/v1.0.1/pint-ae/
    """

    def _export_invoice_filename(self, invoice):
        # OVERRIDE account_edi_ubl_cii
        return f"{invoice.name.replace('/', '_')}_pint_ae.xml"

    # -------------------------------------------------------------------------
    # EXPORT: Templates
    # -------------------------------------------------------------------------

    def _get_customization_id(self, process_type='billing'):
        if process_type == 'billing':
            return 'urn:peppol:pint:billing-1@ae-1'
        return None

    def _ubl_add_invoice_type_code_node(self, vals):
        # EXTENDS account.edi.xml.ubl
        # see https://docs.peppol.eu/poac/ae/v1.0.1/pint-ae/bis/#_tax_invoice
        super()._ubl_add_invoice_type_code_node(vals)
        if vals['document_type'] != 'invoice':
            return

        if vals['invoice'].l10n_ae_is_out_of_scope:
            vals['document_node']['cbc:InvoiceTypeCode']['_text'] = 480

    def _ubl_add_ae_invoice_transaction_type_node(self, vals):
        # EXTENDS account.edi.xml.ubl
        # see https://docs.peppol.eu/poac/ae/v1.0.1/pint-ae/bis/#_invoice_transaction_type_code
        if vals['document_type'] not in ['invoice', 'credit_note']:
            return

        if vals['invoice'].l10n_ae_is_out_of_scope:
            vals['document_node']['cbc:CreditNoteTypeCode']['_text'] = 81

    def _ubl_add_credit_note_type_code_node(self, vals):
        # https://docs.peppol.eu/poac/ae/v1.0.1/pint-ae/bis/#_tax_invoice
        super()._ubl_add_credit_note_type_code_node(vals)
        if vals['document_type'] != 'credit_note':
            return
        vals['document_node']['cbc:InvoiceTypeCode']['_text'] = vals['invoice'].l10n_ae_invoice_transaction_type

    def _ubl_add_party_endpoint_id_node(self, vals):
        # EXTENDS account.edi.ubl
        #
        # By default, invoices are routed to C3 using the buyer's endpoint.
        # However, in the following cases we must override the endpoint and use
        # a predefined one instead. In these scenarios, the document is not sent
        # to the buyer via C3, but only reported to C5.
        #
        # Cases:
        # 1. Deemed Supply (InvoiceTypeCode: X1XXXXXX)
        #    → schemeID: 0235, endpoint: 9900000097
        #
        # 2. Export where the receiver is not on Peppol (InvoiceTypeCode: XXXXXXX1)
        #    → schemeID: 0235, endpoint: 9900000099
        #
        # To be added later Case 3
        # 3. Buyer not subject to UAE e-invoicing
        #    → schemeID: 0235, endpoint: 9900000098
        #
        # Ref:
        # https://docs.peppol.eu/poac/ae/v1.0.1/pint-ae/bis/#_predefined_endpoint
        super()._ubl_add_party_endpoint_id_node(vals)
        invoice_transaction_type = vals['invoice'].l10n_ae_invoice_transaction_type
        if invoice_transaction_type == "01000000":
            vals['party_node']['cbc:EndpointID']['_text'] = '9900000097'
        if invoice_transaction_type == "00000001":
            vals['party_node']['cbc:EndpointID']['_text'] = '9900000099'

    def _add_invoice_payment_means_nodes(self, vals):
        # EXTENDS account.edi.ubl
        #
        # Current implementation follows the standard PaymentMeans structure,
        # but only partially covers the PINT AE specification.
        # Reference:
        # https://docs.peppol.eu/poac/ae/v1.0.1/pint-ae/bis/#_payment_means_information
        #
        # Flows identified:
        #
        # 1. PaymentMeansCode = 30 (credit transfer) is currently handled,
        #    but logic may need alignment with journal/payment method.
        #
        # 2. Card payments are not handled:
        #    Missing support for codes: 48, 54, 55
        #    See: https://docs.peppol.eu/poac/ae/v1.0.1/pint-ae/bis/#_card_payment
        super()._add_invoice_payment_means_nodes(vals)

        nodes = vals['document_node']['cac:PaymentMeans']

        invoice = vals.get('invoice')
        if not invoice:
            return
        payment_means_node = {
            'cbc:PaymentMeansCode': {
                '_text': '1',
                'name': 'Instrument not defined',
            },
        }
        nodes.append(payment_means_node)

    def _add_invoice_header_nodes(self, document_node, vals):
        # EXTENDS account.edi.xml.ubl_bis3
        super()._add_invoice_header_nodes(document_node, vals)
        invoice = vals['invoice']

        self._ubl_add_credit_note_type_code_node(vals)

        # see https://docs.peppol.eu/poac/ae/v1.0.3/pint-ae-sb/bis/#_bis_identifiers
        document_node['cbc:ProfileID'] = {'_text': 'urn:peppol:bis:billing'}
        document_node['cbc:UUID'] = {'_text': invoice._l10n_ae_get_uuid()}

        if vals['document_type'] == 'credit_note' and invoice.l10n_ae_is_volume_discount:
            document_node['cac:DiscrepancyResponse'] = {
                'cbc:ResponseCode': {'_text': 'VD'},
            }

    def _ubl_add_customization_id_node(self, vals):
        # EXTENDS account.edi.xml.ubl_bis3
        super()._ubl_add_customization_id_node(vals)
        vals['document_node']['cbc:CustomizationID']['_text'] = 'urn:peppol:pint:billing-1@sg-1'

    # def _export_invoice_constraints_new(self, invoice, vals):
    #     # EXTENDS account_edi_ubl_cii
    #     constraints = super()._export_invoice_constraints(invoice, vals)

    #     # Tax category must be filled on the line, with a value from SG categories.
    #     for tax_total_node in vals['document_node']['cac:TaxTotal']:
    #         for tax_subtotal_node in tax_total_node['cac:TaxSubtotal']:
    #             for tax_category_node in tax_subtotal_node['cac:TaxCategory']:
    #                 if tax_category_node['cbc:ID']['_text'] not in SG_TAX_CATEGORIES:
    #                     constraints['sg_vat_category_required'] = _("You must set a Singaporean tax category on each taxes of the invoice.")

    #                 # Invoice with GST category code of value 'SR', 'SRCA-S', 'SRCA-C', 'ZR', 'SRRC',
    #                 # 'SROVR-RS', 'SROVR-LVG', 'SRLVG', 'NA' should contain seller address line and seller
    #                 # post code
    #                 if tax_category_node['cbc:ID']['_text'] in SG_GST_CODES_REQUIRING_ADDRESS:
    #                     constraints['sg_seller_street_addr_required'] = \
    #                         self._check_required_fields(vals['supplier'], 'street')
    #                     constraints['sg_seller_post_code_required'] = \
    #                         self._check_required_fields(vals['supplier'], 'zip')

    #     return constraints
