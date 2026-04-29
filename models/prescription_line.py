from odoo import fields,models,api

class PhPrescriptionLine(models.Model):
    _name = 'ph.prescription.line'
    _description = 'Prescription Line'

    prescription_id = fields.Many2one(
        comodel_name='ph.prescription',
        string='Prescription',
        ondelete='cascade',
    )
    medicine_id = fields.Many2one(
        comodel_name='product.template',
        string='Medicine',
        domain=[('is_medicine', '=', True)],
    )
    lot_id = fields.Many2one(
        comodel_name='stock.lot',
        string='Batch / Lot',
    )
    quantity = fields.Float(
        string='Quantity',
        default=1.0,
    )
    unit_price = fields.Float(
        string='Unit Price',
        compute='_compute_unit_price',
        store=True,
    )
    subtotal = fields.Float(
        string='Subtotal',
        compute='_compute_subtotal',
        store=True,
    )
    #هنا بيحسب سعر الدواء من خلال جدول الدوا اللي في البرودكت عشان نسجلها تاني اوتوماتيك في الروشته
    @api.depends('medicine_id')
    def _compute_unit_price(self):
        for line in self:
            line.unit_price = line.medicine_id.list_price if line.medicine_id else 0.0

    @api.depends('quantity', 'unit_price')
    def _compute_subtotal(self):
        for line in self:
            line.subtotal = line.quantity * line.unit_price