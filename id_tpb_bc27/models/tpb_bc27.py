from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
import json

class BeacukaiBC27(models.Model):
    _name = 'tpb.bc27'
    _inherit = ['tpb.abstract.header', 'tpb.abstract.pernyataan'] # Wariskan Header & Tanda Tangan
    _description = 'Dokumen BC 2.7'
    
    # =========================================================
    # 1. DEFINISI RELASI
    # =========================================================
    entitas_ids = fields.One2many('tpb.bc27.entitas', 'header_id', string="Entitas")
    barang_ids = fields.One2many('tpb.bc27.barang', 'header_id', string="Barang")
    dokumen_ids = fields.One2many('tpb.bc27.dokumen', 'header_id', string="Dokumen")
    kemasan_ids = fields.One2many('tpb.bc27.kemasan', 'header_id', string="Kemasan")
    kontainer_ids = fields.One2many('tpb.bc27.kontainer', 'header_id', string="Kontainer")
    pengangkut_ids = fields.One2many('tpb.bc27.pengangkut', 'header_id', string="Pengangkut")

    # =========================================================
    # 2. FIELD TAMBAHAN KHUSUS BC 2.7
    # =========================================================
    jenis_bc27 = fields.Selection([
        ('masuk', 'Pemasukan (Inbound)'),
        ('keluar', 'Pengeluaran (Outbound)')
    ], string="Jenis Transaksi", default='masuk', required=True, tracking=True)

    # Integrasi Stock
    picking_id = fields.Many2one('stock.picking', string='Penerimaan (WH-IN)', readonly=True, copy=False)
    picking_out_id = fields.Many2one('stock.picking', string='Pengeluaran (WH-OUT)', readonly=True, copy=False)
    picking_count = fields.Integer(compute='_compute_picking_count', string='Jumlah Transfer')
    
    purchase_id = fields.Many2one('purchase.order', string="Source PO", readonly=True)

    cif = fields.Float('Total CIF', compute='_compute_totals', store=True, digits=(18, 2))
    netto = fields.Float('Total Netto (Kg)', compute='_compute_totals', store=True, digits=(18, 4))
    harga_penyerahan = fields.Float('Total Harga Penyerahan', compute='_compute_totals', store=True, digits=(18, 2))

    # =========================================================
    # 3. OVERRIDE COMPUTE & METHODS
    # =========================================================
    @api.depends('barang_ids.nilai_cif', 'barang_ids.harga_penyerahan', 'barang_ids.netto')
    def _compute_totals(self):
        """Hitung total dari tabel Barang BC 2.7"""
        for rec in self:
            rec.cif = sum(rec.barang_ids.mapped('nilai_cif'))
            rec.harga_penyerahan = sum(rec.barang_ids.mapped('harga_penyerahan'))
            rec.netto = sum(rec.barang_ids.mapped('netto'))
            
    def _get_kode_dokumen(self):
        """Implementasi Abstract: Kode Dokumen"""
        return "27"

    def _compute_picking_count(self):
        for rec in self:
            count = 0
            if rec.picking_id: count += 1
            if rec.picking_out_id: count += 1
            rec.picking_count = count

    # =========================================================
    # 4. JSON PAYLOAD (THE CORE)
    # =========================================================
    def _prepare_json_payload(self):
        """
        Menyusun Data JSON sesuai Schema CEISA 4.0 untuk BC 2.7
        """
        self.ensure_one()
        
        # Format Tanggal
        tgl_aju = fields.Date.today().strftime('%Y-%m-%d')
        tgl_ttd = self.tanggal_ttd.strftime('%Y-%m-%d') if self.tanggal_ttd else ""
        
        # Identitas Perusahaan (Header)
        comp_vat = self.env.company.vat or "0000000000000000"
        comp_vat_clean = ''.join(filter(str.isdigit, comp_vat))

        # Susun Dictionary Utama
        payload = {
            "asalData": "S",
            "asuransi": 0.0,
            "biayaPengurang": 0.0,
            "biayaTambahan": 0.0,
            "bruto": self.bruto or 0.0,
            "cif": self.cif or 0.0,
            "dasarPengenaanPajak": 0.0, 
            "disclaimer": "1",
            "freight": 0.0,
            "hargaPenyerahan": self.harga_penyerahan or 0.0,
            "jabatanTtd": self.jabatan_ttd or "",
            "jumlahKontainer": len(self.kontainer_ids),
            "kodeDokumen": "27",
            "kodeJenisTpb": self.jenis_tpb_asal_id.code or "",
            "kodeKantor": self.kantor_pabean_asal_id.code or "",
            "kodeKantorTujuan": self.kantor_pabean_tujuan_id.code or "",
            "kodeTps": "", 
            "kodeTujuanPengiriman": self.tujuan_pengiriman or "",
            "kodeTujuanTpb": self.jenis_tpb_tujuan_id.code or "",
            "kodeValuta": self.valuta_id.code or "",
            "kotaTtd": self.kota_ttd or "",
            "namaTtd": self.nama_ttd or "",
            "ndpbm": self.ndpbm or 0.0,
            "netto": self.netto or 0.0,
            "nik": comp_vat_clean, 
            "nilaiBarang": self.cif or 0.0,
            "nilaiJasa": 0.0,
            "nomorAju": self.nomor_aju,
            "seri": 0,
            "tanggalAju": tgl_aju,
            "tanggalTtd": tgl_ttd,
            "uangMuka": 0.0,
            "vd": 0.0,
            "ppnPajak": 0.0,
            "ppnbmPajak": 0.0,
            "tarifPpnPajak": 0.0,
            "tarifPpnbmPajak": 0.0,
            "entitas": [e._get_data_json() for e in self.entitas_ids],
            "barang": [b._get_data_json() for b in self.barang_ids],
            "dokumen": [d._get_data_json() for d in self.dokumen_ids],
            "kemasan": [k._get_data_json() for k in self.kemasan_ids],
            "kontainer": [c._get_data_json() for c in self.kontainer_ids],
            "pengangkut": [p._get_data_json() for p in self.pengangkut_ids],
            "pungutan": []
        }
        
        return payload

    # =========================================================
    # 5. INTEGRASI STOCK (AUTO WH-IN / WH-OUT)
    # =========================================================
    def action_create_wh_in(self):
        """Membuat Dokumen Penerimaan Barang (Incoming Shipment) Otomatis"""
        self.ensure_one()
        if self.jenis_bc27 != 'masuk':
            raise ValidationError("Aksi ini hanya untuk jenis transaksi Pemasukan (Inbound).")
        if self.state not in ['sent', 'done', 'ready']:
             raise ValidationError("Dokumen sebaiknya sudah Ready/Sent sebelum membuat penerimaan barang.")
        if self.picking_id:
            raise ValidationError("Dokumen Penerimaan Barang sudah dibuat sebelumnya.")

        partner = False
        for tipe in ['3', '7', '5']:
            entitas = self.entitas_ids.filtered(lambda e: e.tipe_entitas == tipe)
            if entitas:
                partner = entitas[0].partner_id
                break
        
        if not partner:
            if self.entitas_ids and self.entitas_ids[0].partner_id:
                partner = self.entitas_ids[0].partner_id
            else:
                raise ValidationError("Tidak ditemukan data Partner Odoo di tab Entitas.")

        picking_type = self.env['stock.picking.type'].search([
            ('code', '=', 'incoming'),
            ('warehouse_id.company_id', '=', self.env.company.id)
        ], limit=1)
        
        if not picking_type:
            picking_type = self.env['stock.picking.type'].search([('code', '=', 'incoming')], limit=1)
        if not picking_type:
            raise ValidationError("Tidak ditemukan Tipe Operasi 'Receipts' (Incoming) di sistem.")

        move_lines = []
        for barang in self.barang_ids:
            if not barang.product_id:
                raise ValidationError(f"Barang seri ke-{barang.seri_barang} ({barang.uraian}) belum terhubung ke Product Odoo.")

            move_vals = {
                'name': barang.uraian or barang.product_id.name,
                'product_id': barang.product_id.id,
                'product_uom_qty': barang.jumlah_satuan,
                'product_uom': barang.product_id.uom_id.id,
                'location_id': partner.property_stock_supplier.id or picking_type.default_location_src_id.id,
                'location_dest_id': picking_type.default_location_dest_id.id,
            }
            move_lines.append((0, 0, move_vals))

        picking_vals = {
            'partner_id': partner.id,
            'picking_type_id': picking_type.id,
            'location_id': partner.property_stock_supplier.id or picking_type.default_location_src_id.id,
            'location_dest_id': picking_type.default_location_dest_id.id,
            'origin': self.nomor_aju, 
            'move_ids_without_package': move_lines,
        }

        picking = self.env['stock.picking'].create(picking_vals)
        self.picking_id = picking.id
        return {'type': 'ir.actions.client', 'tag': 'display_notification', 'params': {'title': 'Berhasil', 'message': f"Dokumen Penerimaan {picking.name} berhasil dibuat.", 'type': 'success', 'sticky': False}}

    def action_create_wh_out(self):
        """Membuat Dokumen Pengeluaran Barang (Delivery Order) Otomatis"""
        self.ensure_one()
        if self.jenis_bc27 != 'keluar':
            raise ValidationError("Aksi ini hanya untuk jenis transaksi Pengeluaran (Outbound).")
        if self.state not in ['sent', 'done', 'ready']:
             raise ValidationError("Dokumen sebaiknya sudah Ready/Sent sebelum membuat pengeluaran barang.")
        if self.picking_out_id:
            raise ValidationError("Dokumen Pengeluaran Barang sudah dibuat sebelumnya.")

        partner = False
        # Untuk Pengeluaran, cari Penerima (tipe '8')
        entitas_penerima = self.entitas_ids.filtered(lambda e: e.tipe_entitas == '8')
        if entitas_penerima:
            partner = entitas_penerima[0].partner_id
        
        if not partner:
            raise ValidationError("Tidak ditemukan data Partner (Penerima) di tab Entitas. Harap lengkapi entitas Penerima (8).")

        picking_type = self.env['stock.picking.type'].search([
            ('code', '=', 'outgoing'),
            ('warehouse_id.company_id', '=', self.env.company.id)
        ], limit=1)
        
        if not picking_type:
            picking_type = self.env['stock.picking.type'].search([('code', '=', 'outgoing')], limit=1)
        if not picking_type:
            raise ValidationError("Tidak ditemukan Tipe Operasi 'Delivery' (Outgoing) di sistem.")

        move_lines = []
        for barang in self.barang_ids:
            if not barang.product_id:
                raise ValidationError(f"Barang seri ke-{barang.seri_barang} ({barang.uraian}) belum terhubung ke Product Odoo.")

            move_vals = {
                'name': barang.uraian or barang.product_id.name,
                'product_id': barang.product_id.id,
                'product_uom_qty': barang.jumlah_satuan,
                'product_uom': barang.product_id.uom_id.id,
                'location_id': picking_type.default_location_src_id.id,
                'location_dest_id': partner.property_stock_customer.id or picking_type.default_location_dest_id.id,
            }
            move_lines.append((0, 0, move_vals))

        picking_vals = {
            'partner_id': partner.id,
            'picking_type_id': picking_type.id,
            'location_id': picking_type.default_location_src_id.id,
            'location_dest_id': partner.property_stock_customer.id or picking_type.default_location_dest_id.id,
            'origin': self.nomor_aju, 
            'move_ids_without_package': move_lines,
        }

        picking = self.env['stock.picking'].create(picking_vals)
        self.picking_out_id = picking.id
        return {'type': 'ir.actions.client', 'tag': 'display_notification', 'params': {'title': 'Berhasil', 'message': f"Dokumen Pengeluaran {picking.name} berhasil dibuat.", 'type': 'success', 'sticky': False}}

    def action_view_picking(self):
        self.ensure_one()
        picking_ids = []
        if self.picking_id: picking_ids.append(self.picking_id.id)
        if self.picking_out_id: picking_ids.append(self.picking_out_id.id)
        
        if not picking_ids:
            return
            
        if len(picking_ids) == 1:
            return {
                'name': 'Transfer Barang',
                'view_mode': 'form',
                'res_model': 'stock.picking',
                'res_id': picking_ids[0],
                'type': 'ir.actions.act_window',
            }
        else:
            return {
                'name': 'Transfer Barang',
                'view_mode': 'tree,form',
                'res_model': 'stock.picking',
                'domain': [('id', 'in', picking_ids)],
                'type': 'ir.actions.act_window',
            }