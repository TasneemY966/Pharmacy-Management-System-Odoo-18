from odoo import models, fields, api
from odoo.exceptions import ValidationError


class PhPrescription(models.Model):
    _name = 'ph.prescription' #جدول الروشته
    _description = 'Pharmacy Prescription'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name desc'
    #use case 2
    name = fields.Char(
        string='Reference',
        readonly=True,
        default='New',
        copy=False,
    )
    patient_name = fields.Char(
        string='Patient Name',
        required=True,
        tracking=True,)
    doctor_name = fields.Char(
        string='Doctor Name',
        tracking=True,
    )
    date = fields.Date(
        string='Date',
        default=fields.Date.today,
    )
    pharmacist_id = fields.Many2one(
        comodel_name='res.users',
        string='Pharmacist',
        default=lambda self: self.env.user,
        tracking=True,
    )
    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('confirmed', 'Confirmed'),
            ('delivered', 'Delivered'),
        ],
        string='Status',
        default='draft',
        tracking=True,
    )
    line_ids = fields.One2many( # كام سطر دوا في الروشته
        comodel_name='ph.prescription.line',
        inverse_name='prescription_id',
        string='Medicine Lines',
    )
    amount_total = fields.Float(
        string='Total Amount',
        compute='_compute_amount_total',
        store=True,
    )
    invoice_id = fields.Many2one(
        'account.move',
        string="Invoice",
        readonly=True,
    )
    picking_id = fields.Many2one(
            'stock.picking',
            string="Delivery",
            readonly=True
        )
    medicine_id = fields.Many2one(
        comodel_name='product.template',
        string='Medicine',
        domain=[('is_medicine', '=', True)],
    )
    lot_id = fields.Many2one('stock.lot', string="Lot")
    sale_id = fields.Many2one('sale.order', string="Sale Order")
    @api.depends('line_ids.subtotal') #نملى السعر اتوماتيك من خلال عدد الادويه
    def _compute_amount_total(self):
        for rec in self:
            rec.amount_total = sum(rec.line_ids.mapped('subtotal'))

    
    def action_confirm(self):
        for rec in self:
            if rec.name == 'New':
                rec.name = self.env['ir.sequence'].next_by_code(
                    'seq_name'
                )
        
        for line in rec.line_ids:
            if line.medicine_id.expiry_date:
                if line.medicine_id.expiry_date < fields.Date.today():
                    raise ValidationError(
                        f"Cannot sell expired medicine: {line.medicine_id.name}"
                    )
            rec.state = 'confirmed'

    def action_deliver(self):
        for rec in self:

            if not rec.line_ids:
                raise ValidationError("No medicines to deliver")

            if rec.picking_id:
                raise ValidationError("Delivery already created")

            # Locations
            stock_location = self.env.ref('stock.stock_location_stock')
            customer_location = self.env.ref('stock.stock_location_customers')

            # Picking type (Delivery Orders)
            picking_type = self.env['stock.picking.type'].search([
                ('code', '=', 'outgoing')
            ], limit=1)

            if not picking_type:
                raise ValidationError("No outgoing picking type found")

            # Create delivery
            picking = self.env['stock.picking'].create({
                'picking_type_id': picking_type.id,
                'location_id': stock_location.id,
                'location_dest_id': customer_location.id,
                'origin': rec.name,
            })

            # Create stock moves
            moves = []
            for line in rec.line_ids:

                if not line.medicine_id:
                    continue

                move = self.env['stock.move'].create({
                    'name': line.medicine_id.name,
                    'product_id': line.medicine_id.id,
                    'product_uom_qty': line.quantity,
                    'product_uom': line.medicine_id.uom_id.id,
                    'location_id': stock_location.id,
                    'location_dest_id': customer_location.id,
                    'picking_id': picking.id,
                })

                moves.append((move, line))

            # Confirm & reserve
            picking.action_confirm()
            picking.action_assign()

            # Set done quantities (WITH LOT SUPPORT)
            for move, line in moves:

                if not move.move_line_ids:
                    vals = {
                        'move_id': move.id,
                        'product_id': move.product_id.id,
                        'product_uom_id': move.product_uom.id,
                        'quantity': move.product_uom_qty, 
                        'location_id': move.location_id.id,
                        'location_dest_id': move.location_dest_id.id,
                    }

                    
                    if move.product_id.tracking != 'none':
                        if not line.lot_id:
                            raise ValidationError(
                                f"Lot/Serial number required for {move.product_id.name}"
                            )
                        vals['lot_id'] = line.lot_id.id

                    self.env['stock.move.line'].create(vals)

                else:
                    for ml in move.move_line_ids:
                        ml.quantity = move.product_uom_qty

                        if move.product_id.tracking != 'none':
                            if not line.lot_id:
                                raise ValidationError(
                                    f"Lot/Serial number required for {move.product_id.name}"
                                )
                            ml.lot_id = line.lot_id.id

            # Validate picking (DOES STOCK MOVEMENT)
            picking.button_validate()

            # Link picking to prescription
            rec.picking_id = picking.id

            # Update state
            rec.state = 'delivered'
    def action_view_invoice(self):
        self.ensure_one()

        return {
            'type': 'ir.actions.act_window',
            'name': 'Invoice',
            'res_model': 'account.move',
            'res_id': self.invoice_id.id,
            'view_mode': 'form',
        }     
    def action_invoice(self):
        for rec in self:

            # create invoice
            invoice = self.env['account.move'].create({
                'move_type': 'out_invoice',
                'partner_id': self.env.user.partner_id.id,
                'invoice_date': fields.Date.today(),
            })

            # add lines
            for line in rec.line_ids:
                self.env['account.move.line'].create({
                    'move_id': invoice.id,
                    'product_id': line.medicine_id.id,
                    'quantity': line.quantity,
                    'price_unit': line.unit_price,
                })

            # link invoice
            rec.invoice_id = invoice.id

            # update state
            # rec.state = 'delivered'

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'res_id': invoice.id,
            'view_mode': 'form',
        }

    def action_create_sale(self):
        for rec in self:

            if rec.sale_id:
                raise ValidationError("Sale already created")

            # create sale order
            sale = self.env['sale.order'].create({
                'partner_id': self.env.user.partner_id.id,
            })

            # add lines
            for line in rec.line_ids:
                self.env['sale.order.line'].create({
                    'order_id': sale.id,
                    'product_id': line.medicine_id.id,
                    'product_uom_qty': line.quantity,
                    'price_unit': line.unit_price,
                    'name': line.medicine_id.name,
                })

            # 🔥 confirm sale ONLY (no invoice)
            sale.action_confirm()

            rec.sale_id = sale.id
    @api.constrains('patient_name')
    def _check_patient(self):
        for rec in self:
            if not rec.patient_name:
                raise ValidationError("Patient name is required")
    def print_report(self):
        return self.env.ref('pharmacy_management.action_report_pre').report_action(self)