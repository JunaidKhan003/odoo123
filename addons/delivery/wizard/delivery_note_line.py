# Part of Odoo. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models


class DeliveryNoteWizardLine(models.TransientModel):
    _name = "delivery.note.wizard.line"
    _description = "Delivery Note Line"

    note_id = fields.Many2one(string="Delivery Note Reference", comodel_name="delivery.note.wizard")
    product_id = fields.Many2one(
        string="Product", comodel_name="product.product", related="sale_order_line_id.product_id"
    )
    product_image = fields.Image(related="product_id.image_128")
    product_uom_id = fields.Many2one(
        string="Unit", comodel_name="uom.uom", related="sale_order_line_id.product_uom_id"
    )
    product_uom_qty = fields.Float(
        string="Quantity", compute="_compute_product_uom_qty", store=True, readonly=False
    )
    quantity_ordered = fields.Float(string="Quantity Ordered", compute="_compute_ordered_quantity")
    sale_order_line_id = fields.Many2one(
        string="Source Sale Order Line", comodel_name="sale.order.line"
    )

    @api.depends("sale_order_line_id.product_uom_qty", "sale_order_line_id.qty_delivered")
    def _compute_product_uom_qty(self):
        for line in self:
            line.product_uom_qty = (
                line.sale_order_line_id.product_uom_qty - line.sale_order_line_id.qty_delivered
            )

    @api.depends("sale_order_line_id.product_uom_qty", "sale_order_line_id.qty_delivered")
    def _compute_ordered_quantity(self):
        for line in self:
            line.quantity_ordered = (
                line.sale_order_line_id.product_uom_qty - line.sale_order_line_id.qty_delivered
            )

    def _get_lang(self):
        """Determine language to use for translated description."""
        return self.note_id.partner_id.lang or self.env.user.lang

    def _get_line_representation(self):
        self.ensure_one()
        return "%d %s %s" % (
            self.product_uom_qty,
            self.product_id.with_context(display_default_code=False).display_name,
            self.product_uom_id.name
            if self.env["res.groups"]._is_feature_enabled("uom.group_uom")
            else "",
        )
