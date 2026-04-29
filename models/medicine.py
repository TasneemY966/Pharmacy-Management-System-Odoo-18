from datetime import timedelta

from odoo import fields,api,models
from odoo.exceptions import ValidationError


class PhMedicine(models.Model):
    _inherit = 'product.template'
    #use case 1
    is_medicine = fields.Boolean(string='Is Medicine', default=False)
    requires_prescription = fields.Boolean(string='Requires Prescription')
    expiry_date = fields.Date(string='Expiry Date')
    min_stock_qty = fields.Float(string='Minimum Stock Quantity')
    
    is_low_stock = fields.Boolean(
        string='Low Stock',
        compute='_compute_is_low_stock',
        store=True,
    )
    stock_alert_state = fields.Selection([
        ('valid', 'valid'),
        ('expiring_soon', 'Expiring Soon'),
        ('expired', 'Expired'),
    ], 
    string="Alert Status", compute='_compute_stock_alert_state', store=True)
    @api.depends('qty_available', 'min_stock_qty')
    def _compute_is_low_stock(self):
        for record in self:
            record.is_low_stock = record.qty_available < record.min_stock_qty

    @api.depends('expiry_date')
    def _compute_stock_alert_state(self):
        today = fields.Date.today()
        soon = today + timedelta(days=30)
        for rec in self:
            if not rec.expiry_date:
                rec.stock_alert_state = 'valid'
            elif rec.expiry_date < today:
                rec.stock_alert_state = 'expired'
            elif rec.expiry_date <= soon:
                rec.stock_alert_state = 'expiring_soon'
            else:
                rec.stock_alert_state = 'valid'
    @api.constrains('min_stock_qty')
    def _check_min_stock(self):
        for record in self:
            if record.min_stock_qty < 0:
                raise ValidationError(
                    "Minimum stock quantity cannot be negative."
                )

    @api.constrains('expiry_date')
    def _check_expiry_date(self):
        for record in self:
            if record.expiry_date and record.expiry_date < fields.Date.today():
                raise ValidationError(
                    "Expiry date cannot be in the past."
                )
                
    def check_expiry(self):
        medicines = self.search([('is_medicine', '=', True)])

        for med in medicines:
            if med.expiry_date:
                if med.expiry_date < fields.Date.today():
                    med.message_post(body="Medicine expired!")
                elif med.expiry_date <= fields.Date.today() + timedelta(days=30):
                    med.message_post(body="Expiring soon!")