from odoo import models, fields, api

class TpbAbstractKemasan(models.AbstractModel):
    _name = 'tpb.abstract.kemasan'
    _description = 'Template Data Kemasan'
    _order = 'id asc'

    # Note: header_id dihapus di sini, ada di child model

    jumlah = fields.Integer('Jumlah Kemasan', required=True)
    
    # DOMAIN SUDAH BENAR ('18')
    jenis_kemasan_id = fields.Many2one('tpb.referensi', string="Jenis Kemasan",
                                       domain=[('kategori_index', '=', '18')], required=True)
    
    merek = fields.Char('Merek Kemasan', default="-")
    
    def _get_data_json(self):
        # --- Logic Seri Otomatis ---
        seq = 1
        if hasattr(self, 'header_id') and self.header_id:
            try:
                # Pakai getattr supaya aman
                siblings = getattr(self.header_id, 'kemasan_ids', False)
                if siblings:
                    # Konversi ke list untuk indexing aman
                    sibling_list = list(siblings)
                    if self in sibling_list:
                        seq = sibling_list.index(self) + 1
            except Exception:
                pass

        return {
            "jumlahKemasan": self.jumlah or 0, 
            "kodeJenisKemasan": self.jenis_kemasan_id.code or "", 
            "merkKemasan": self.merek or "-",
            "seriKemasan": seq
        }