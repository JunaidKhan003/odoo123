# Part of Odoo. See LICENSE file for full copyright and licensing details.
{
    'name': 'Web Icons',
    'category': 'Hidden',
    'summary': 'Centralises icon fonts and provides Material Symbols font subsetting tooling.',
    'description': 'See README',
    'depends': ['web'],
    'auto_install': True,
    'assets': {
        'web.material_symbols_outlined': [
            # CSS tries the generated subset first; falls back to the full font
            # if the subset has not been generated yet (run: odoo-bin generate_icons).
            '/web_icons/static/src/materialsymbols/material_symbols_outlined.css',
        ],
        'web.material_symbols_sharp': [
            '/web_icons/static/src/materialsymbols/MaterialSymbolsSharp_wgth-400_opsz-24.woff2',
            '/web_icons/static/src/materialsymbols/material_symbols_sharp.css',
        ],
        'web.odoo_ui_icons': [
            '/web_icons/static/lib/fonts/odoo_ui_icons.woff2',
            '/web_icons/static/lib/fonts/odoo_ui_icons.woff',
            '/web_icons/static/lib/odoo_ui_icons.css',
        ],
        'web.icons_fonts': [
            'web_icons/static/src/icons.scss',
        ],
        'web.assets_backend': [
            ('remove', 'web/static/src/webclient/icons.scss'),
        ],
        'web_icons.assets': [
            'web_icons/static/src/services/icon_service.js',
            'web_icons/static/src/material_symbols_icons.js',
        ],
    },
    'author': 'Odoo S.A.',
    'license': 'LGPL-3',
}
