from odoo import models, fields, api

class TpbAbstractDokumen(models.AbstractModel):
    _name = 'tpb.abstract.dokumen'
    _description = 'Template Dokumen Pelengkap Pabean'
    _order = 'seri asc' 

    # Note: Relasi header_id DIHAPUS dari sini. 
    # Nanti didefinisikan di modul turunan (misal: tpb.bc27.dokumen)

    seri = fields.Integer('Seri', default=1)
    
    # --- Detail Dokumen ---
    # PERBAIKAN: Domain harus '8' (Referensi Dokumen), bukan '99'
    kode_dokumen_id = fields.Many2one('tpb.referensi', string="Jenis Dokumen",
                                      domain=[('kategori_index', '=', '8')], required=True)
    
    nomor_dokumen = fields.Char('Nomor Dokumen', required=True)
    tanggal_dokumen = fields.Date('Tanggal Dokumen', required=True)

    # --- Upload File (Arsip Internal Odoo) ---
    file_upload = fields.Binary('File Scan', attachment=True, help="Upload PDF/Image dokumen asli")
    file_name = fields.Char('Nama File')
    
    def _get_data_json(self):
        """
        Generate JSON Dokumen.
        Logic Seri: Otomatis 1, 2, 3 berdasarkan urutan baris visual (re-index).
        """
        seq_dokumen = self.seri or 1
        
        # Cek apakah model anak punya field header_id (biasanya punya)
        if hasattr(self, 'header_id') and self.header_id:
            try:
                # Asumsi nama relasi di header adalah 'dokumen_ids'
                # Kita pakai getattr untuk menghindari error jika field belum ke-load
                siblings = getattr(self.header_id, 'dokumen_ids', False)
                if siblings:
                    # Ambil index diri sendiri dalam list saudara-saudaranya
                    # Konversi ke list dulu untuk mencari index
                    sibling_list = list(siblings)
                    if self in sibling_list:
                         seq_dokumen = sibling_list.index(self) + 1
            except Exception:
                pass

        return {
            "idDokumen": "", # Selalu string kosong untuk pengajuan baru
            "kodeDokumen": self.kode_dokumen_id.code or "",
            "nomorDokumen": self.nomor_dokumen or "-",
            "seriDokumen": seq_dokumen,
            "tanggalDokumen": str(self.tanggal_dokumen) if self.tanggal_dokumen else ""
        }