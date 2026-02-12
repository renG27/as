from odoo import models, fields, api

class TpbAbstractEntitas(models.AbstractModel):
    _name = 'tpb.abstract.entitas'
    _description = 'Template Entitas Dokumen TPB'
    _order = 'tipe_entitas asc' 

    # --- INTEGRASI PARTNER ODOO ---
    partner_id = fields.Many2one(
        'res.partner',
        string="Ambil Data Kontak",
        help="Pilih Partner dari database Odoo untuk auto-fill data"
    )

    # --- IDENTITAS UTAMA ---
    tipe_entitas = fields.Selection([
        ('3', 'PENGUSAHA TPB (3)'),
        ('5', 'IMPORTIR (5)'),
        ('7', 'PEMILIK BARANG (7)'),
        ('8', 'PENERIMA BARANG (8)'),
        ('9', 'PPJK (9)'),
    ], string="Tipe Entitas", required=True)

    jenis_identitas_id = fields.Many2one(
        'tpb.referensi',
        string="Jenis Identitas",
        domain=[('kategori_index', '=', '16')],
        help="Contoh: 5 (NPWP 15 Digit)"
    )
    
    nomor_identitas = fields.Char('Nomor Identitas (NPWP/KTP)', required=True)
    nitku = fields.Char('NITKU (22 Digit)', help="Jika NPWP 16 digit, tambahkan 6 digit NITKU")
    nama = fields.Char('Nama Perusahaan/Orang', required=True)
    alamat = fields.Text('Alamat Lengkap', required=True)
    
    # --- FIELD KHUSUS (IZIN TPB) ---
    nomor_izin_tpb = fields.Char('Nomor Izin TPB', help="Wajib untuk Pengusaha TPB")
    tanggal_izin_tpb = fields.Date('Tanggal Izin TPB')
    nib = fields.Char('NIB')
    
    api_id = fields.Many2one(
        'tpb.referensi',
        string="Jenis API",
        domain=[('kategori_index', '=', '14')]
    )
    
    status_pengusaha_id = fields.Many2one(
        'tpb.referensi',
        string="Status Pengusaha",
        domain=[('kategori_index', '=', '44')]
    )

    # --- LOGIC AUTO-FILL ---
    @api.onchange('partner_id')
    def _onchange_partner_id(self):
        if self.partner_id:
            self.nama = self.partner_id.name
            
            if self.partner_id.vat:
                clean_vat = ''.join(filter(str.isdigit, self.partner_id.vat))
                self.nomor_identitas = clean_vat
            
            alamat_parts = [
                self.partner_id.street,
                self.partner_id.street2,
                self.partner_id.city,
                self.partner_id.state_id.name if self.partner_id.state_id else False,
                self.partner_id.zip
            ]
            self.alamat = ", ".join([str(p) for p in alamat_parts if p])

    def _get_data_json(self):
        seq_entitas = 1

        if hasattr(self, 'header_id') and self.header_id:
            try:
                siblings = getattr(self.header_id, 'entitas_ids', False)
                if siblings:
                    sibling_list = list(siblings)
                    sibling_list.sort(key=lambda x: x.tipe_entitas or '99')
                    if self in sibling_list:
                        seq_entitas = sibling_list.index(self) + 1
            except Exception:
                pass 

        tgl_izin = str(self.tanggal_izin_tpb) if self.tanggal_izin_tpb else ""
        clean_id = self.nomor_identitas.replace('.', '').replace('-', '') if self.nomor_identitas else ""

        # ✅ SAFE ACCESS (ANTI _unknown)
        api_code = self.api_id.code if self.api_id and self.api_id.exists() else ""
        jenis_identitas_code = (
            self.jenis_identitas_id.code
            if self.jenis_identitas_id and self.jenis_identitas_id.exists()
            else "5"
        )
        status_code = (
            self.status_pengusaha_id.code
            if self.status_pengusaha_id and self.status_pengusaha_id.exists()
            else ""
        )

        return {
            "alamatEntitas": self.alamat or "-",
            "kodeEntitas": self.tipe_entitas,
            "kodeJenisApi": api_code,
            "kodeJenisIdentitas": jenis_identitas_code,
            "kodeStatus": status_code,
            "namaEntitas": self.nama or "-",
            "nibEntitas": self.nib or "",
            "nomorIdentitas": clean_id,
            "nomorIjinEntitas": self.nomor_izin_tpb or "",
            "seriEntitas": seq_entitas,
            "tanggalIjinEntitas": tgl_izin
        }
