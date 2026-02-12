from odoo import models, fields, api

class TpbAbstractBarang(models.AbstractModel):
    _name = 'tpb.abstract.barang'
    _description = 'Template Barang Dokumen TPB'
    _order = 'seri_barang asc'

    product_id = fields.Many2one(
        'product.product',
        string="Ambil Data Produk",
        help="Pilih Produk dari Master Odoo untuk auto-fill"
    )

    seri_barang = fields.Integer('Seri', default=1)

    hs_code = fields.Char('HS Code', size=12)
    kode_barang = fields.Char('Kode Barang Internal')
    uraian = fields.Text('Uraian Barang', required=True)
    merk = fields.Char('Merek')
    tipe = fields.Char('Tipe')
    ukuran = fields.Char('Ukuran')
    spesifikasi_lain = fields.Text('Spesifikasi Lain')

    jumlah_satuan = fields.Float('Jumlah Satuan', digits=(18, 4), required=True)

    satuan_id = fields.Many2one(
        'tpb.referensi',
        string="Satuan (UoM)",
        domain=[('kategori_index', '=', '40')],
        required=True
    )

    netto = fields.Float('Netto (Kg)', digits=(18, 4), default=0.0)
    volume = fields.Float('Volume (m3)', digits=(18, 4), default=0.0)

    nilai_cif = fields.Float('Nilai CIF (Asing)', digits=(18, 2), default=0.0)
    cif_rupiah = fields.Float('CIF Rupiah', digits=(18, 2), readonly=True)
    harga_penyerahan = fields.Float('Harga Penyerahan', digits=(18, 2), default=0.0)

    # =========================================================
    # SAFE CREATE
    # =========================================================
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('product_id'):
                product = self.env['product.product'].browse(vals['product_id']).exists()
                if not product:
                    continue  # 🔒 cegah _unknown

                # HS Code
                if not vals.get('hs_code'):
                    if hasattr(product, 'hscode') and product.hscode:
                        vals['hs_code'] = getattr(product.hscode, 'code', product.hscode.name)
                    elif hasattr(product, 'hs_code') and product.hs_code:
                        vals['hs_code'] = product.hs_code

                # Uraian & Kode
                if not vals.get('uraian'):
                    vals['uraian'] = product.name or ""
                if not vals.get('kode_barang'):
                    vals['kode_barang'] = product.default_code or ""

                # Mapping UoM -> Referensi 40
                if not vals.get('satuan_id') and product.uom_id:
                    uom_code = product.uom_id.name.split()[0].upper()
                    ref = self.env['tpb.referensi'].search([
                        ('kategori_index', '=', '40'),
                        ('code', '=', uom_code)
                    ], limit=1)
                    if ref:
                        vals['satuan_id'] = ref.id

        return super().create(vals_list)

    # =========================================================
    # SAFE ONCHANGE
    # =========================================================
    @api.onchange('product_id')
    def _onchange_product_id(self):
        product = self.product_id.exists()
        if not product:
            return  # 🔒 cegah _unknown

        # Kode & Uraian
        self.kode_barang = product.default_code or ""
        desc = product.name or ""
        if product.description_sale:
            desc += f" {product.description_sale}"
        self.uraian = desc

        # HS Code
        if hasattr(product, 'hscode') and product.hscode:
            self.hs_code = getattr(product.hscode, 'code', product.hscode.name)
        elif hasattr(product, 'hs_code') and product.hs_code:
            self.hs_code = product.hs_code

        # Satuan
        if product.uom_id:
            uom_code = product.uom_id.name.split()[0].upper()
            ref_satuan = self.env['tpb.referensi'].search([
                ('kategori_index', '=', '40'),
                ('code', '=', uom_code)
            ], limit=1)
            if ref_satuan:
                self.satuan_id = ref_satuan.id
