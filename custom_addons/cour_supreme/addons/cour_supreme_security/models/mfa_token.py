# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, AccessError
import pyotp
import qrcode
import io
import base64
from datetime import datetime, timedelta
import secrets
import logging

_logger = logging.getLogger(__name__)


class MFAToken(models.Model):
    _name = 'cour.supreme.mfa.token'
    _description = 'Token d\'authentification multi-facteurs'
    _order = 'create_date desc'
    _rec_name = 'user_id'

    user_id = fields.Many2one(
        'res.users',
        string='Utilisateur',
        required=True,
        ondelete='cascade',
        help="Utilisateur propriétaire du token MFA"
    )
    
    secret_key = fields.Char(
        string='Clé secrète',
        required=True,
        help="Clé secrète pour la génération des codes TOTP"
    )
    
    backup_codes = fields.Text(
        string='Codes de secours',
        help="Codes de secours pour l'authentification (JSON)"
    )
    
    qr_code = fields.Binary(
        string='QR Code',
        compute='_compute_qr_code',
        help="QR Code pour configurer l'application d'authentification"
    )
    
    is_verified = fields.Boolean(
        string='Vérifié',
        default=False,
        help="Indique si le token MFA a été vérifié"
    )
    
    last_used = fields.Datetime(
        string='Dernière utilisation',
        help="Date de dernière utilisation du token"
    )
    
    usage_count = fields.Integer(
        string='Nombre d\'utilisations',
        default=0,
        help="Nombre de fois que le token a été utilisé"
    )
    
    active = fields.Boolean(
        string='Actif',
        default=True,
        help="Indique si le token MFA est actif"
    )
    
    # Métadonnées de sécurité
    created_ip = fields.Char(
        string='IP de création',
        help="Adresse IP lors de la création du token"
    )
    
    last_verification_ip = fields.Char(
        string='IP dernière vérification',
        help="Adresse IP de la dernière vérification"
    )
    
    device_info = fields.Text(
        string='Informations appareil',
        help="Informations sur l'appareil utilisé"
    )
    
    _sql_constraints = [
        ('unique_user', 'UNIQUE(user_id)', 'Un utilisateur ne peut avoir qu\'un seul token MFA actif'),
    ]

    @api.depends('secret_key', 'user_id')
    def _compute_qr_code(self):
        """Génère le QR Code pour l'application d'authentification"""
        for token in self:
            if token.secret_key and token.user_id:
                # Créer l'URI TOTP
                totp_uri = pyotp.totp.TOTP(token.secret_key).provisioning_uri(
                    name=token.user_id.email or token.user_id.login,
                    issuer_name="Cour Suprême du Sénégal"
                )
                
                # Générer le QR Code
                qr = qrcode.QRCode(version=1, box_size=10, border=5)
                qr.add_data(totp_uri)
                qr.make(fit=True)
                
                img = qr.make_image(fill_color="black", back_color="white")
                
                # Convertir en base64
                buffer = io.BytesIO()
                img.save(buffer, format='PNG')
                token.qr_code = base64.b64encode(buffer.getvalue())
            else:
                token.qr_code = False

    @api.model
    def create(self, vals):
        """Override pour générer automatiquement la clé secrète"""
        if 'secret_key' not in vals:
            vals['secret_key'] = pyotp.random_base32()
        
        # Générer les codes de secours
        if 'backup_codes' not in vals:
            vals['backup_codes'] = self._generate_backup_codes()
        
        # Capturer l'IP de création
        request = getattr(self.env, 'request', None)
        if request:
            vals['created_ip'] = request.httprequest.environ.get('REMOTE_ADDR')
            vals['device_info'] = request.httprequest.environ.get('HTTP_USER_AGENT')
        
        return super().create(vals)

    def _generate_backup_codes(self):
        """Génère des codes de secours"""
        codes = []
        for _ in range(10):  # 10 codes de secours
            code = secrets.token_hex(4).upper()  # Code de 8 caractères
            codes.append(code)
        
        return '\n'.join(codes)

    def verify_token(self, token_code, is_backup_code=False):
        """Vérifie un code d'authentification"""
        self.ensure_one()
        
        if not self.active:
            raise ValidationError(_("Le token MFA n'est pas actif"))
        
        if is_backup_code:
            return self._verify_backup_code(token_code)
        else:
            return self._verify_totp_code(token_code)

    def _verify_totp_code(self, token_code):
        """Vérifie un code TOTP"""
        try:
            totp = pyotp.TOTP(self.secret_key)
            
            # Vérifier le code avec une fenêtre de tolérance
            is_valid = totp.verify(token_code, valid_window=1)
            
            if is_valid:
                self._update_usage_stats()
                return True
            
            return False
            
        except Exception as e:
            _logger.error(f"Erreur lors de la vérification TOTP: {e}")
            return False

    def _verify_backup_code(self, backup_code):
        """Vérifie un code de secours"""
        if not self.backup_codes:
            return False
        
        codes = self.backup_codes.split('\n')
        backup_code = backup_code.upper().strip()
        
        if backup_code in codes:
            # Retirer le code utilisé
            codes.remove(backup_code)
            self.backup_codes = '\n'.join(codes)
            
            self._update_usage_stats()
            
            # Log de sécurité
            self.env['cour.supreme.audit.log'].log_security_event(
                f"Code de secours MFA utilisé par {self.user_id.name}",
                severity='medium'
            )
            
            return True
        
        return False

    def _update_usage_stats(self):
        """Met à jour les statistiques d'utilisation"""
        request = getattr(self.env, 'request', None)
        
        vals = {
            'last_used': fields.Datetime.now(),
            'usage_count': self.usage_count + 1,
            'is_verified': True
        }
        
        if request:
            vals['last_verification_ip'] = request.httprequest.environ.get('REMOTE_ADDR')
        
        self.write(vals)

    def regenerate_secret(self):
        """Régénère la clé secrète"""
        self.ensure_one()
        
        # Vérifier les permissions
        if not self.env.user.has_group('cour_supreme_base.group_cour_supreme_admin'):
            if self.user_id != self.env.user:
                raise AccessError(_("Vous ne pouvez régénérer que votre propre token MFA"))
        
        new_secret = pyotp.random_base32()
        new_backup_codes = self._generate_backup_codes()
        
        self.write({
            'secret_key': new_secret,
            'backup_codes': new_backup_codes,
            'is_verified': False,
            'usage_count': 0
        })
        
        # Log de sécurité
        self.env['cour.supreme.audit.log'].log_security_event(
            f"Token MFA régénéré pour {self.user_id.name}",
            severity='high'
        )
        
        return True

    def disable_mfa(self):
        """Désactive le MFA pour l'utilisateur"""
        self.ensure_one()
        
        # Vérifier les permissions
        if not self.env.user.has_group('cour_supreme_base.group_cour_supreme_admin'):
            if self.user_id != self.env.user:
                raise AccessError(_("Vous ne pouvez désactiver que votre propre MFA"))
        
        self.active = False
        
        # Log de sécurité
        self.env['cour.supreme.audit.log'].log_security_event(
            f"MFA désactivé pour {self.user_id.name}",
            severity='high'
        )
        
        return True

    def get_backup_codes_display(self):
        """Retourne les codes de secours formatés pour l'affichage"""
        self.ensure_one()
        
        if not self.backup_codes:
            return []
        
        codes = self.backup_codes.split('\n')
        # Formater les codes pour l'affichage (XXXX-XXXX)
        formatted_codes = []
        for code in codes:
            if len(code) == 8:
                formatted_codes.append(f"{code[:4]}-{code[4:]}")
            else:
                formatted_codes.append(code)
        
        return formatted_codes

    @api.model
    def is_mfa_required(self, user):
        """Vérifie si le MFA est requis pour un utilisateur"""
        Config = self.env['cour.supreme.config']
        
        # Vérifier si le MFA est activé globalement
        mfa_enabled = Config.get_param('cour_supreme.mfa.enabled', False)
        if not mfa_enabled:
            return False
        
        # Vérifier les rôles obligatoires
        mandatory_roles = Config.get_param('cour_supreme.mfa.mandatory_roles', [])
        if user.grade in mandatory_roles:
            return True
        
        # Vérifier si l'utilisateur a activé volontairement le MFA
        token = self.search([('user_id', '=', user.id), ('active', '=', True)], limit=1)
        return bool(token)

    @api.model
    def setup_mfa_for_user(self, user_id):
        """Configure le MFA pour un utilisateur"""
        user = self.env['res.users'].browse(user_id)
        
        # Vérifier si l'utilisateur a déjà un token
        existing_token = self.search([('user_id', '=', user_id)], limit=1)
        if existing_token:
            if existing_token.active:
                raise ValidationError(_("L'utilisateur a déjà un token MFA actif"))
            else:
                # Réactiver le token existant
                existing_token.active = True
                existing_token.regenerate_secret()
                return existing_token
        
        # Créer un nouveau token
        token = self.create({'user_id': user_id})
        
        # Log de sécurité
        self.env['cour.supreme.audit.log'].log_security_event(
            f"MFA configuré pour {user.name}",
            severity='medium'
        )
        
        return token

    def action_show_qr_code(self):
        """Action pour afficher le QR Code"""
        self.ensure_one()
        
        return {
            'type': 'ir.actions.act_window',
            'name': _('Configuration MFA'),
            'res_model': 'cour.supreme.mfa.token',
            'res_id': self.id,
            'view_mode': 'form',
            'view_id': self.env.ref('cour_supreme_security.view_mfa_token_qr_form').id,
            'target': 'new',
        }

    def action_show_backup_codes(self):
        """Action pour afficher les codes de secours"""
        self.ensure_one()
        
        return {
            'type': 'ir.actions.act_window',
            'name': _('Codes de secours MFA'),
            'res_model': 'cour.supreme.mfa.token',
            'res_id': self.id,
            'view_mode': 'form',
            'view_id': self.env.ref('cour_supreme_security.view_mfa_token_backup_form').id,
            'target': 'new',
        }