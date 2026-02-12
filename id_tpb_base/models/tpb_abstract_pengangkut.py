from odoo import models, fields, api

class TpbAbstractPengangkut(models.AbstractModel):
    _name = 'tpb.abstract.pengangkut'
    _description = 'Template Data Pengangkut'
    _order = 'id asc'

    # Note: header_id dihapus (defined di child module)

    # --- Standard CEISA Fields ---
    nama_sarana = fields.Char('Nama Sarana Pengangkut', required=True, help="Contoh: Truck B 1234 CD / KM. Meratus")
    nomor_polisi = fields.Char('Nomor Polisi / Flight No', required=True)
    
    # 1. Cara Angkut (Laut, Kereta, Darat, Udara, Pos, Multimoda, Instalasi, Perairan, Lainnya) -> Index 4
    cara_angkut_id = fields.Many2one('tpb.referensi', string="Cara Angkut",
                                     domain=[('kategori_index', '=', '4')])
    
    # 2. Bendera (Negara) -> Index 38
    bendera_id = fields.Many2one('tpb.referensi', string="Bendera",
                                 domain=[('kategori_index', '=', '38')])
    
    def _get_data_json(self):
        # --- Logic Seri Otomatis ---
        seq = 1
        # Cek apakah child model punya header_id
        if hasattr(self, 'header_id') and self.header_id:
            try:
                # Pakai getattr supaya aman
                siblings = getattr(self.header_id, 'pengangkut_ids', False)
                if siblings:
                    sibling_list = list(siblings)
                    if self in sibling_list:
                        seq = sibling_list.index(self) + 1
            except Exception:
                pass

        return {
            "kodeBendera": self.bendera_id.code or "",
            "kodeCaraAngkut": self.cara_angkut_id.code or "",
            "namaPengangkut": self.nama_sarana or "", 
            "nomorPengangkut": self.nomor_polisi or "",
            "seriPengangkut": str(seq) # Schema BC minta string
        }