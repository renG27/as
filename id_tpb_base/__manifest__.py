# -*- coding: utf-8 -*-
{
    'name': "Bea Cukai TPB Base",

    'summary': """
        Module Dasar (Core) untuk Integrasi CEISA 4.0""",

    'description': """
        Module ini adalah pondasi untuk modul TPB lainnya (BC 2.7, 2.3, 4.0).
        Berisi:
        1. Konfigurasi API CEISA (User/Pass)
        2. Master Data (Referensi, Kantor Pabean, dll)
        3. Abstract Models (Template Header, Barang, Entitas)
        
        Module ini TIDAK memiliki menu transaksi dokumen, hanya konfigurasi.
    """,

    'author': "MH",
    'category': 'Customs',
    'version': '0.1',

    # Dependency cuma butuh base & mail (untuk chatter/log)
    'depends': ['base', 'mail'],

    # Data yang akan kita load bertahap
    'data': [
        'security/ir.model.access.csv',
        'data/referensi_data.xml',
        
        'views/tpb_config_views.xml',
        'views/tpb_referensi_views.xml',
        'views/tpb_menu_items.xml',
    ],
    
    'installable': True,
    'application': False, # False karena ini library/base
    'auto_install': False,
    'license': 'LGPL-3',
}