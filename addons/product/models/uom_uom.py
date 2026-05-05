# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import models, fields, _
from odoo.fields import Domain


class UomUom(models.Model):
    _inherit = 'uom.uom'

    def _domain_product_uoms(self):
        domain = []
        if self.env.context.get("product_id"):
            domain.append(Domain('product_id', '=', self.env.context['product_id']))
        if self.env.context.get("product_ids"):
            domain.append(Domain('product_id', 'in', self.env.context['product_ids']))
        return Domain.OR(domain) if domain else Domain.TRUE

    product_uom_ids = fields.One2many('product.uom', 'uom_id', string='Barcodes', domain=_domain_product_uoms)

    def action_open_packaging_barcodes(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Packaging Barcodes'),
            'res_model': 'product.uom',
            'view_mode': 'list',
            'view_id': self.env.ref('product.product_uom_list_view').id,
            'domain': [('uom_id', '=', self.id)],
        }

    def action_view_packaging_barcodes(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('product.product_uom_action_view_list')
        action['domain'] = [('product_id', 'in', self.env.context.get('product_ids')), ('uom_id', '=', self.id)]
        action['context'] = {
            **self.env.context,
            'uom_ids': self.ids,
        }
        return action
