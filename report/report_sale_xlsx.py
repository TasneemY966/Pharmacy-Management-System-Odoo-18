from odoo import models


class PrescriptionXlsx(models.AbstractModel):
    _name = 'report.pharmacy_management.report_sale_xlsx'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, wizard):

        sheet = workbook.add_worksheet('Prescriptions')

        
        header_format = workbook.add_format({
            'bold': True,
            'border': 1,
            'align': 'center',
            'bg_color': '#D3D3D3'
        })

        text_format = workbook.add_format({
            'border': 1
        })

       
        headers = [
            'Reference', 'Patient', 'Doctor',
            'Date', 'Pharmacist', 'State', 'Total'
        ]

        for col, header in enumerate(headers):
            sheet.write(0, col, header, header_format)

        
        domain = [
            ('date', '>=', data['date_from']),
            ('date', '<=', data['date_to']),
        ]

        if data['state'] != 'all':
            domain.append(('state', '=', data['state']))

        prescriptions = self.env['ph.prescription'].search(domain)

       
        row = 1
        for rec in prescriptions:
            sheet.write(row, 0, rec.name, text_format)
            sheet.write(row, 1, rec.patient_name, text_format)
            sheet.write(row, 2, rec.doctor_name or '', text_format)
            sheet.write(row, 3, str(rec.date), text_format)
            sheet.write(row, 4, rec.pharmacist_id.name, text_format)
            sheet.write(row, 5, rec.state, text_format)
            sheet.write(row, 6, rec.amount_total, text_format)
            row += 1

        # Adjust width
        sheet.set_column(0, 6, 20)