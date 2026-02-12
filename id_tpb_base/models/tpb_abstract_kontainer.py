from odoo import models, fields, api

class TpbAbstractKontainer(models.AbstractModel):
    _name = 'tpb.abstract.kontainer'
    _description = 'Template Data Kontainer'
    _order = 'id asc'

    # Note: header_id dihapus (defined di child module)

    nomor = fields.Char('Nomor Kontainer', required=True)
    
    # 1. Ukuran (20ft, 40ft, 45ft) -> Index 50
    ukuran_id = fields.Many2one('tpb.referensi', string="Ukuran",
                                domain=[('kategori_index', '=', '50')], required=True) 
    
    # 2. Jenis Load (FCL/LCL/Empty) -> Index 19
    jenis_kontainer_id = fields.Many2one('tpb.referensi', string="Jenis Load (FCL/LCL)",
                                         domain=[('kategori_index', '=', '19')], required=True)

    # 3. Tipe Kontainer (General/Reefer/Open Top) -> Index 45
    tipe_kontainer_id = fields.Many2one('tpb.referensi', string="Tipe Kontainer",
                                        domain=[('kategori_index', '=', '45')], required=True)
    
    def _get_data_json(self):
        # --- Logic Seri Otomatis ---
        seq = 1
        if hasattr(self, 'header_id') and self.header_id:
            try:
                # Pakai getattr supaya aman kalau field belum ready
                siblings = getattr(self.header_id, 'kontainer_ids', False)
                if siblings:
                    # Konversi ke list untuk indexing aman
                    sibling_list = list(siblings)
                    if self in sibling_list:
                        seq = sibling_list.index(self) + 1
            except Exception:
                pass

        return {
            "nomorKontainer": self.nomor or "",
            "kodeUkuranKontainer": self.ukuran_id.code or "", 
            "kodeJenisKontainer": self.jenis_kontainer_id.code or "", 
            "kodeTipeKontainer": self.tipe_kontainer_id.code or "",
            "seriKontainer": seq
        }