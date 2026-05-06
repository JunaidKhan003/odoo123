# Part of Odoo. See LICENSE file for full copyright and licensing details.
{
    'name': 'Malta - Accounting',
    'website': 'https://www.odoo.com/documentation/latest/applications/finance/fiscal_localizations.html',
    'icon': '/account/static/description/l10n.png',
    'countries': ['mt'],
    'description': """
Malta basic package that contains the chart of accounts, the taxes, tax reports, etc.
    """,
<<<<<<< 48052d4da6f0d44c558a58e2f3677f1ddbfeec4f
||||||| b5d2706e92ac446b1a9c2b9503a8d1ee2b26ffb7
    'version': '1.0',
=======
    'version': '1.1',
>>>>>>> 8921186850e31c53072d49a5dc760192f3edb902
    'category': 'Accounting/Localizations/Account Charts',
    'depends': [
        'account',
        'base_vat',
        'account_edi_ubl_cii',
    ],
    'auto_install': ['account'],
    'data': [
        'data/menuitem_data.xml',
        'data/account_tax_report_data.xml',
    ],
    'demo': [
        'demo/demo_company.xml',
    ],
    'author': 'Odoo S.A.',
    'license': 'LGPL-3',
}
