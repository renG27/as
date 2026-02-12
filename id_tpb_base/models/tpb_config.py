from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
import requests
import json
import logging
from datetime import datetime, timedelta

_logger = logging.getLogger(__name__)

class TpbConfig(models.Model):
    _name = 'tpb.config'
    _description = 'Konfigurasi Koneksi CEISA 4.0'
    _inherit = ['mail.thread']

    name = fields.Char(default='Konfigurasi CEISA')
    environment = fields.Selection([
        ('dev', 'Development / Sandbox'),
        ('demo', 'Demo / UAT'),   # Mode Simulasi
        ('prod', 'Production')
    ], string="Environment", default='dev', required=True, tracking=True)

    # --- CREDENTIALS ---
    username = fields.Char('Username / Client ID', required=True, tracking=True)
    password = fields.Char('Password / Client Secret', required=True)
    api_key = fields.Char('Beacukai-Api-Key', help="Header: beacukai-api-key (Opsional)")
    
    # --- ENDPOINTS ---
    # 1. DEVELOPMENT
    base_url_dev = fields.Char('Base URL (Dev)', default='https://apis-gw.beacukai.go.id/v2/openapi')
    token_url_dev = fields.Char('Token URL (Dev)', default='https://apis-gw.beacukai.go.id/invoke/pub.apigateway.oauth2/getAccessToken')
    
    # 2. DEMO / UAT (Baru)
    base_url_demo = fields.Char('Base URL (Demo)', default='https://apis-gw.beacukai.go.id/v2/openapi')
    token_url_demo = fields.Char('Token URL (Demo)', default='https://apis-gw.beacukai.go.id/invoke/pub.apigateway.oauth2/getAccessToken')

    # 3. PRODUCTION
    base_url_prod = fields.Char('Base URL (Prod)', default='https://apis-gw.beacukai.go.id/v2/openapi')
    token_url_prod = fields.Char('Token URL (Prod)', default='https://apis-gw.beacukai.go.id/invoke/pub.apigateway.oauth2/getAccessToken')

    # --- TOKEN STORAGE ---
    access_token = fields.Text('Access Token', readonly=True)
    token_expiry = fields.Datetime('Token Expiry', readonly=True)

    def get_base_url(self):
        """Mengambil URL API (Resource) sesuai Environment yang dipilih"""
        self.ensure_one()
        if self.environment == 'dev':
            return self.base_url_dev
        elif self.environment == 'demo':
            return self.base_url_demo
        else:
            return self.base_url_prod

    def _get_token_url(self):
        """Mengambil URL Token (Auth) sesuai Environment yang dipilih"""
        self.ensure_one()
        if self.environment == 'dev':
            return self.token_url_dev
        elif self.environment == 'demo':
            return self.token_url_demo
        else:
            return self.token_url_prod

    def action_test_connection(self):
        """Test koneksi dengan meminta token baru"""
        self.ensure_one()
        try:
            # Memaksa refresh token (force_refresh=True)
            # Ini akan memicu _get_valid_token untuk membuat Token Baru (Real atau Dummy)
            self._get_valid_token(force_refresh=True)
            
            # Ambil expiry yang baru saja disimpan
            expiry_str = self.token_expiry.strftime('%Y-%m-%d %H:%M:%S') if self.token_expiry else "-"
            
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Koneksi Berhasil!',
                    'message': f"Token didapat dari server {self.environment.upper()}.\nValid sampai: {expiry_str}",
                    'type': 'success',
                    'sticky': False,

                    # Parameter 'next' akan dieksekusi otomatis oleh Odoo setelah notifikasi muncul.
                    # tag 'reload' berfungsi merefresh form view agar field Access Token di layar berubah.
                    'next': {'type': 'ir.actions.client', 'tag': 'reload'},
                }
            }
        except Exception as e:
            raise ValidationError(f"Koneksi Gagal: {str(e)}")

    def _get_valid_token(self, force_refresh=False):
        """Dapatkan token yang valid. Jika expired, minta baru."""
        self.ensure_one()
        now = datetime.now()
        
        # =========================================================
        # [LOGIKA DEMO / UAT]
        # =========================================================
        if self.environment == 'demo':
            # Jika user HANYA KIRIM DATA (bukan tes koneksi), dan token manual masih ada, pakai itu.
            if self.access_token and not force_refresh:
                return self.access_token
            
            # JIKA TEST KONEKSI (force_refresh=True) ATAU Token Kosong:
            # Generate Token Dummy Baru + Update Database
            _logger.info("Demo Mode: Generating Mock Token & Updating DB")
            
            # 1. Bikin Token Unik (biar kelihatan berubah)
            mock_token = f"MOCK-TOKEN-DEMO-{now.strftime('%Y%m%d-%H%M%S')}"
            
            # 2. Set Expired 1 Jam dari sekarang
            expires_in = 3600 
            expiry_time = now + timedelta(seconds=expires_in)
            
            # 3. SIMPAN KE DATABASE (PENTING! Biar form terisi)
            self.write({
                'access_token': mock_token,
                'token_expiry': expiry_time
            })
            # self.env.cr.commit() # Optional: Commit jika perlu update UI instant saat wizard
            
            return mock_token
        
        # =========================================================
        # [LOGIKA REAL (DEV / PROD)]
        # =========================================================
        
        # 1. Cek token lama (Buffer 5 menit sebelum expired)
        if not force_refresh and self.access_token and self.token_expiry and self.token_expiry > (now + timedelta(minutes=5)):
            return self.access_token

        # 2. Request Baru ke Internet
        token_url = self._get_token_url() 
        
        headers = {'Content-Type': 'application/x-www-form-urlencoded'}
        data = {
            'grant_type': 'client_credentials',
            'client_id': self.username,
            'client_secret': self.password,
            'scope': 'openid profile'
        }

        try:
            _logger.info(f"Requesting Token to {token_url} (Env: {self.environment})")
            response = requests.post(token_url, data=data, headers=headers, timeout=30)
            response.raise_for_status()
            
            res_json = response.json()
            new_token = res_json.get('access_token')
            expires_in = res_json.get('expires_in', 3600)
            
            if not new_token:
                raise Exception("Response tidak mengandung access_token")

            # 3. Simpan Token Asli ke Database
            self.write({
                'access_token': new_token,
                'token_expiry': now + timedelta(seconds=int(expires_in))
            })
            # self.env.cr.commit() 
            return new_token

        except requests.exceptions.RequestException as e:
            msg = f"HTTP Error: {e}"
            if e.response is not None:
                msg += f"\nBody: {e.response.text}"
            _logger.error(msg)
            raise ValidationError(msg)