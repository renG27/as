from odoo import models, fields, api

class TpbReferensi(models.Model):
    _name = 'tpb.referensi'
    _description = 'Master Referensi Pabean (CEISA)'
    _rec_name = 'display_name'
    _order = 'code asc'

    kategori_index = fields.Selection([

    # === Referensi Umum ===
    ('1', 'Referensi Asal Barang'),
    ('2', 'Referensi Asal Barang FTZ'),
    ('3', 'Referensi Bank'),
    ('4', 'Referensi Cara Angkut'),
    ('5', 'Referensi Cara Bayar'),
    ('6', 'Referensi Cara Dagang'),
    ('7', 'Referensi Daerah Asal'),
    ('8', 'Referensi Dokumen'),
    ('9', 'Referensi Entitas'),
    ('10', 'Referensi Fasilitas'),
    ('11', 'Referensi Fasilitas Tarif'),
    ('12', 'Referensi Ijin'),
    ('13', 'Referensi Incoterm'),
    ('14', 'Referensi Jenis API'),
    ('15', 'Referensi Jenis Ekspor'),
    ('16', 'Referensi Jenis Identitas'),
    ('17', 'Referensi Jenis Jaminan'),
    ('18', 'Referensi Jenis Kemasan'),
    ('19', 'Referensi Jenis Kontainer'),
    ('20', 'Referensi Jenis Transaksi Perdagangan'),
    ('21', 'Referensi Jenis Pengangkutan'),
    ('22', 'Referensi Jenis PIB / Prosedur'),
    ('23', 'Referensi Kode Jenis Impor'),
    ('24', 'Referensi Jenis Pungutan'),
    ('25', 'Referensi Jenis Tanda Pengaman'),
    ('26', 'Referensi Jenis Tarif'),
    ('27', 'Referensi Jenis TPB'),
    ('28', 'Referensi Jenis VD'),
    ('29', 'Referensi Kantor'),
    ('30', 'Referensi Kategori Ekspor'),
    ('31', 'Referensi Komoditi Cukai'),
    ('32', 'Referensi Kategori Barang'),
    ('33', 'Referensi Kategori Keluar FTZ'),
    ('34', 'Referensi Kategori Konsolidator'),
    ('35', 'Referensi Kategori Masuk FTZ'),
    ('36', 'Referensi Kondisi Barang'),
    ('37', 'Referensi Lokasi Bayar'),
    ('38', 'Referensi Negara'),
    ('39', 'Referensi Respon'),
    ('40', 'Referensi Satuan Barang'),
    ('41', 'Referensi Spesifikasi Khusus'),
    ('42', 'Referensi Spesifikasi Khusus Detail'),
    ('43', 'Referensi Status'),
    ('44', 'Referensi Status Pengusaha'),
    ('45', 'Referensi Tipe Kontainer'),
    ('46', 'Referensi Tujuan Pemasukan'),
    ('47', 'Referensi Tujuan Pengeluaran'),
    ('48', 'Referensi Tujuan Pengiriman'),
    ('49', 'Referensi Tutup Pu'),
    ('50', 'Referensi Ukuran Kontainer'),
    ('51', 'Referensi Valuta'),

    # === Barang Kiriman ===
    ('52', 'Barang Kiriman - Jenis Aju'),
    ('53', 'Barang Kiriman - Kode Jenis PIBK'),
    ('54', 'Barang Kiriman - Jenis Aju CN FTZ'),
    ('55', 'Barang Kiriman - Kode Jenis PIBK CN FTZ'),
    ('56', 'Barang Kiriman - Kategori Barang Kiriman'),
    ('57', 'Barang Kiriman - Kondisi Barang'),
    ('58', 'Barang Kiriman - Badan Usaha Penerima dan Pengirim'),
    ('59', 'Barang Kiriman - Kode Status'),

], string="Kategori Referensi", required=True, index=True)


    code = fields.Char('Kode Referensi', required=True, index=True)
    name = fields.Char('Uraian', required=True)
    active = fields.Boolean(default=True)
    display_name = fields.Char(compute='_compute_display_name', store=True)

    _sql_constraints = [
        ('unique_code_kategori', 'unique(kategori_index, code)', 
         'Kode referensi harus unik dalam satu kategori!')
    ]

    @api.depends('code', 'name')
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f"[{rec.code}] {rec.name}"