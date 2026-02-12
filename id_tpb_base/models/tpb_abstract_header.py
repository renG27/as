from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
import json
import datetime
import logging

_logger = logging.getLogger(__name__)

class TpbAbstractHeader(models.AbstractModel):
    _name = 'tpb.abstract.header'
    _description = 'Template Header Dokumen TPB'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'nomor_aju'

    # --- IDENTITAS DOKUMEN (STANDARD) ---
    nomor_aju = fields.Char('Nomor Pengajuan', readonly=True, copy=False, default='Draft',
                            help="26 Digit: KodeKantor(4)+KodeDok(2)+Unik(6)+Tgl(8)+Seq(6)", tracking=True)
    
    # --- HASIL RESPON CEISA ---
    nomor_bc = fields.Char('Nomor Pendaftaran (BC)', readonly=True, copy=False, tracking=True)
    tanggal_bc = fields.Date('Tanggal Pendaftaran', readonly=True, copy=False, tracking=True)
    respon_ceisa = fields.Text('Log Respon CEISA', readonly=True, help="Menyimpan respon mentah dari CEISA")

    # --- KANTOR & PABEAN (STANDARD) ---
    # PERBAIKAN: Domain '29' (Referensi Kantor)
    kantor_pabean_asal_id = fields.Many2one('tpb.referensi', string="Kantor Pabean Asal",
                                            domain=[('kategori_index', '=', '29')], required=True, tracking=True)
    
    # PERBAIKAN: Domain '27' (Referensi Jenis TPB)
    jenis_tpb_asal_id = fields.Many2one('tpb.referensi', string="Jenis TPB Asal",
                                        domain=[('kategori_index', '=', '27')], required=True)
    
    # PERBAIKAN: Domain '29' (Referensi Kantor)
    kantor_pabean_tujuan_id = fields.Many2one('tpb.referensi', string="Kantor Pabean Tujuan",
                                              domain=[('kategori_index', '=', '29')]) 
    
    # PERBAIKAN: Domain '27' (Referensi Jenis TPB)
    jenis_tpb_tujuan_id = fields.Many2one('tpb.referensi', string="Jenis TPB Tujuan",
                                          domain=[('kategori_index', '=', '27')])
    
    tujuan_pengiriman = fields.Selection([
        ('1', 'PENYERAHAN BKP'),
        ('2', 'PENYERAHAN JKP'),
        ('3', 'RETUR'),
        ('4', 'NON PENYERAHAN'),
        ('5', 'LAINNYA')
    ], string="Tujuan Pengiriman")

    # --- FINANCIAL & WEIGHT (STANDARD) ---
    # PERBAIKAN: Domain '51' (Referensi Valuta)
    valuta_id = fields.Many2one('tpb.referensi', string="Valuta", domain=[('kategori_index', '=', '51')])
    
    ndpbm = fields.Float('NDPBM (Kurs)', digits=(12, 4), default=1.0)
    
    # Field Total (Compute method harus di-override di child class)
    cif = fields.Float('Total CIF', digits=(18, 2), readonly=True)
    bruto = fields.Float('Bruto (Kg)', digits=(18, 4))
    netto = fields.Float('Netto (Kg)', digits=(18, 4), readonly=True)


    # --- STATE WORKFLOW ---
    state = fields.Selection([
        ('draft', 'Draft'),
        ('ready', 'Ready to Send'),
        ('sent', 'Sent to CEISA'),
        ('done', 'Selesai / Terbit BC'),
        ('reject', 'Ditolak / Reject'),
    ], default='draft', string="Status", tracking=True)

    # =========================================================================
    # METHODS (TIDAK ADA PERUBAHAN LOGIC DI BAWAH INI)
    # =========================================================================
    
    def _get_kode_dokumen(self):
        raise NotImplementedError("Modul turunan harus implementasi _get_kode_dokumen()")

    def _prepare_json_payload(self):
        raise NotImplementedError("Modul turunan harus implementasi _prepare_json_payload()")

    def action_generate_nomor_aju(self):
        for rec in self:
            if not rec.kantor_pabean_asal_id:
                raise ValidationError("Pilih Kantor Pabean Asal terlebih dahulu.")
            
            kode_kantor = rec.kantor_pabean_asal_id.code[:4] 
            kode_dok = self._get_kode_dokumen()
            
            company_npwp = self.env.company.vat or "123456789012345"
            unik_perusahaan = company_npwp.replace('.','').replace('-','')[:6] 
            
            tanggal = datetime.date.today().strftime('%Y%m%d')
            
            sequence = self.env['ir.sequence'].next_by_code(f'tpb.bc{kode_dok}.aju') or '000000'
            
            rec.nomor_aju = f"{kode_kantor}{kode_dok}{unik_perusahaan}{tanggal}{sequence}"
            rec.state = 'ready'

    def action_kirim_ceisa(self):
        self.ensure_one()
        if not self.nomor_aju or self.nomor_aju == 'Draft':
            self.action_generate_nomor_aju()

        payload = self._prepare_json_payload()
        
        try:
            endpoint = "/document?isFinal=false" 
            response = self.env['tpb.api.service'].post_document(endpoint, payload)
            
            status_msg = response.get('status', '')
            msg = response.get('message', 'Sukses terkirim')
            
            self.respon_ceisa = json.dumps(response, indent=2)
            self.message_post(body=f"Data terkirim ke CEISA.<br/>Status: {status_msg}<br/>Message: {msg}")
            
            self.state = 'sent'
            
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Sukses Kirim',
                    'message': 'Data berhasil dikirim. Silakan tunggu beberapa saat lalu klik "Cek Status".',
                    'type': 'success',
                    'sticky': False,
                }
            }

        except Exception as e:
            self.message_post(body=f"Gagal kirim CEISA: {str(e)}", message_type='comment', subtype_xmlid='mail.mt_note')
            raise ValidationError(f"Gagal Kirim: {str(e)}")

    def action_cek_status(self):
        self.ensure_one()
        if not self.nomor_aju:
            raise ValidationError("Nomor Aju belum ada.")

        endpoint = "/document/status"
        params = {'nomorAju': self.nomor_aju}

        try:
            response = self.env['tpb.api.service'].get_document(endpoint, params=params)
            self.respon_ceisa = json.dumps(response, indent=2)
            
            data = response.get('data', response) 
            status_dok = data.get('status', data.get('statusDokumen', ''))
            nomor_bc = data.get('nomorDaftar', '')
            tanggal_bc = data.get('tanggalDaftar', '')
            note = data.get('keterangan', '')

            log_msg = f"Status Terkini: <b>{status_dok}</b>"
            
            if nomor_bc:
                self.nomor_bc = nomor_bc
                if tanggal_bc:
                    try:
                        self.tanggal_bc = datetime.datetime.strptime(tanggal_bc[:10], '%Y-%m-%d').date()
                    except:
                        pass
                
                self.state = 'done'
                log_msg += f"<br/>No BC: {nomor_bc}"
                type_notif = 'success'
                title_notif = 'Dokumen Diterima!'

            elif 'tolak' in str(status_dok).lower() or 'reject' in str(status_dok).lower():
                self.state = 'reject'
                log_msg += f"<br/>Alasan: {note}"
                type_notif = 'warning'
                title_notif = 'Dokumen Ditolak'
            else:
                type_notif = 'info'
                title_notif = 'Status: ' + str(status_dok)

            self.message_post(body=log_msg)

            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': title_notif,
                    'message': f"Status dokumen: {status_dok}",
                    'type': type_notif,
                    'sticky': False,
                }
            }

        except Exception as e:
            raise ValidationError(f"Gagal Cek Status: {str(e)}")