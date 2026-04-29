{
    'name': 'pharmacy management',
    'version': '1.0',
    'icon':'pharmacy_management/static/description/pha.jpg',
    'depends': ['sale','account','product','stock','sale_stock','mail'],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'security/ir.model.access.xml',
        'data/sequence.xml',
        'data/cron.xml',
        'wizard/prescription_export_wizard.xml',
        'views/medicine_views.xml',
        'views/prescription_views.xml',
        'views/menu.xml',
        'report/report_prescription.xml',
        'report/report_prescription_template.xml',
        'report/report_prescription_xlsx.xml',
         
    ],
    'installable': True,
    'application': True,
}