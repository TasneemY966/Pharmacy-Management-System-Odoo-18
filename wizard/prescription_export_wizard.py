from odoo import models, fields, api
from odoo.exceptions import ValidationError



class PrescriptionExportWizard(models.TransientModel):
    _name = 'prescription.export.wizard'
    _description = 'Export Prescriptions to Excel'

    date_from = fields.Date(string="From Date", required=True)
    date_to = fields.Date(string="To Date", required=True)

    state = fields.Selection([
        ('all', 'All'),
        ('confirmed', 'Confirmed'),
        ('delivered', 'Delivered'),
    ], default='all')

    file_data = fields.Binary("File")
    file_name = fields.Char("File Name")

    
    def action_export(self):
        if self.date_from > self.date_to:
            raise ValidationError("From Date cannot be after To Date")

        data = {
            'date_from': self.date_from,
            'date_to': self.date_to,
            'state': self.state,
        }

        return self.env.ref('pharmacy_management.action_report_sale_excel').report_action(self, data=data)