from odoo import models, fields, api

# =============================================================================
# 1. ENTITAS
# =============================================================================
class TpbBc27Entitas(models.Model):
    _name = 'tpb.bc27.entitas'
    _inherit = 'tpb.abstract.entitas'
    _description = 'Entitas BC 2.7'

    header_id = fields.Many2one('tpb.bc27', string="Header BC 2.7", ondelete='cascade')

# =============================================================================
# 2. BARANG
# =============================================================================
class TpbBc27Barang(models.Model):
    _name = 'tpb.bc27.barang'
    _inherit = 'tpb.abstract.barang'
    _description = 'Barang BC 2.7'

    header_id = fields.Many2one('tpb.bc27', string="Header BC 2.7", ondelete='cascade')
    
    # Relasi ke Bahan Baku (Hanya didefinisikan sekali di sini)
    bahan_baku_ids = fields.One2many('tpb.bc27.bahan.baku', 'barang_id', string="Bahan Baku")

    @api.depends('nilai_cif', 'header_id.ndpbm')
    def _compute_cif_rupiah(self):
        for rec in self:
            kurs = rec.header_id.ndpbm or 1.0
            rec.cif_rupiah = rec.nilai_cif * kurs

# =============================================================================
# 3. BAHAN BAKU (SUDAH DIPERBAIKI: HANYA SATU DEFINISI)
# =============================================================================
class TpbBc27BahanBaku(models.Model):
    _name = 'tpb.bc27.bahan.baku'
    _description = 'Bahan Baku (Dokumen Asal)'

    barang_id = fields.Many2one('tpb.bc27.barang', ondelete='cascade')
    
    asal_bahan_baku = fields.Selection([
        ('0', 'IMPOR'),
        ('1', 'LOKAL')
    ], string="Asal Bahan Baku", required=True, default='1')

    # Dokumen Asal
    kode_dokumen_asal_id = fields.Many2one('tpb.referensi', string="Dokumen Asal", 
                                           domain=[('kategori_index', '=', '8')]) 
    kantor_asal_id = fields.Many2one('tpb.referensi', string="Kantor Asal",
                                     domain=[('kategori_index', '=', '29')])
    
    nomor_aju_asal = fields.Char('Nomor Aju Asal', size=26)
    nomor_daftar_asal = fields.Char('Nomor Daftar')
    tanggal_daftar_asal = fields.Date('Tanggal Daftar')
    seri_barang_asal = fields.Integer('Seri Barang Asal')

    # Detail Barang
    hs_code = fields.Char('HS Code')
    uraian = fields.Text('Uraian')
    kode_barang = fields.Char('Kode Barang')
    jumlah_satuan = fields.Float('Jumlah', digits=(18, 4))
    satuan_id = fields.Many2one('tpb.referensi', domain=[('kategori_index', '=', '40')])
    
    # Nilai
    cif = fields.Float('CIF (Asing)', digits=(18, 2))
    cif_rupiah = fields.Float('CIF Rupiah', compute='_compute_cif_rupiah', store=True, digits=(18, 2))
    harga_penyerahan = fields.Float('Harga Penyerahan', digits=(18, 2))

    @api.depends('cif', 'barang_id.header_id.ndpbm')
    def _compute_cif_rupiah(self):
        for rec in self:
            kurs = rec.barang_id.header_id.ndpbm if rec.barang_id and rec.barang_id.header_id else 0.0
            rec.cif_rupiah = rec.cif * kurs

    def _get_data_json(self):
        try:
            siblings = self.barang_id.bahan_baku_ids
            seq_bahan_baku = list(siblings).index(self) + 1
        except Exception:
            seq_bahan_baku = 1

        return {
            "cif": self.cif or 0.0,
            "cifRupiah": self.cif_rupiah or 0.0,
            "hargaPenyerahan": self.harga_penyerahan or 0.0,
            "jumlahSatuan": self.jumlah_satuan or 0.0,
            "kodeAsalBahanBaku": self.asal_bahan_baku,
            "kodeBarang": self.kode_barang or "",
            "kodeDokAsal": self.kode_dokumen_asal_id.code or "",
            "kodeKantor": self.kantor_asal_id.code or "",
            "kodeSatuanBarang": self.satuan_id.code or "",
            "nomorAjuDokAsal": self.nomor_aju_asal or "",
            "nomorDaftarDokAsal": self.nomor_daftar_asal or "",
            "posTarif": self.hs_code or "",
            "seriBahanBaku": seq_bahan_baku,
            "seriBarang": self.barang_id.seri_barang,
            "seriBarangDokAsal": self.seri_barang_asal or 0,
            "tanggalDaftarDokAsal": str(self.tanggal_daftar_asal) if self.tanggal_daftar_asal else "",
            "uraianBarang": self.uraian or "",
            "bahanBakuTarif": [] 
        }

# =============================================================================
# 4. SUPPORTING LINES (DOKUMEN, KEMASAN, KONTAINER, PENGANGKUT)
# =============================================================================
class TpbBc27Dokumen(models.Model):
    _name = 'tpb.bc27.dokumen'
    _inherit = 'tpb.abstract.dokumen'
    header_id = fields.Many2one('tpb.bc27', string="Header BC 2.7", ondelete='cascade')

class TpbBc27Kemasan(models.Model):
    _name = 'tpb.bc27.kemasan'
    _inherit = 'tpb.abstract.kemasan'
    header_id = fields.Many2one('tpb.bc27', string="Header BC 2.7", ondelete='cascade')

class TpbBc27Kontainer(models.Model):
    _name = 'tpb.bc27.kontainer'
    _inherit = 'tpb.abstract.kontainer'
    header_id = fields.Many2one('tpb.bc27', string="Header BC 2.7", ondelete='cascade')

class TpbBc27Pengangkut(models.Model):
    _name = 'tpb.bc27.pengangkut'
    _inherit = 'tpb.abstract.pengangkut'
    header_id = fields.Many2one('tpb.bc27', string="Header BC 2.7", ondelete='cascade')