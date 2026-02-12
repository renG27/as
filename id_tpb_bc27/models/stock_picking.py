from odoo import models, fields, api

class StockPicking(models.Model):
    _inherit = 'stock.picking'

    # Relasi ke BC 2.7
    tpb_bc27_id = fields.Many2one('tpb.bc27', string="Referensi BC 2.7", readonly=True, ondelete='set null')
    
    # Info tambahan untuk dilihat orang gudang tanpa buka modul BC
    beacukai_state = fields.Selection(related='tpb_bc27_id.state', string="Status Bea Cukai")
    nomor_aju_bc = fields.Char(related='tpb_bc27_id.nomor_aju', string="Nomor Aju BC")
    nomor_daftar_bc = fields.Char(related='tpb_bc27_id.nomor_bc', string="No Pendaftaran BC")

    def button_validate(self):
        """
        Contoh Security Guard:
        Mencegah validasi jika status BC belum Done (opsional, bisa dimatikan)
        """
        for res in self:
            if res.tpb_bc27_id and res.tpb_bc27_id.state != 'done':
                # Kamu bisa ganti ini jadi warning atau biarkan saja tergantung kebijakan
                pass
        return super(StockPicking, self).button_validate()