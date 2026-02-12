from odoo import models, fields, api

class TpbAbstractPernyataan(models.AbstractModel):
    _name = 'tpb.abstract.pernyataan'
    _description = 'Template Pernyataan & Tanda Tangan'

    # --- TAB PERNYATAAN ---
    kota_ttd = fields.Char('Tempat / Kota', required=True, default='Jakarta')
    tanggal_ttd = fields.Date('Tanggal TTD', default=fields.Date.context_today, required=True)
    nama_ttd = fields.Char('Nama Penandatangan', required=True)
    jabatan_ttd = fields.Char('Jabatan', required=True)

    def _get_pernyataan_json(self):
        """
        Helper untuk mengambil data pernyataan dalam format JSON (dict).
        Bisa dipanggil oleh method _prepare_json_payload di Header.
        """
        return {
            "kotaTtd": self.kota_ttd or "",
            "tanggalTtd": str(self.tanggal_ttd) if self.tanggal_ttd else "",
            "namaTtd": self.nama_ttd or "",
            "jabatanTtd": self.jabatan_ttd or "",
        }