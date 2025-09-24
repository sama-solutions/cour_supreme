# -*- coding: utf-8 -*-

from odoo import models, fields, api
from cryptography.fernet import Fernet
import base64
import json
import logging

_logger = logging.getLogger(__name__)


class EncryptionMixin(models.AbstractModel):
    _name = 'cour.supreme.encryption.mixin'
    _description = 'Mixin pour le chiffrement des données sensibles'

    def _get_encryption_key(self):
        """Récupère la clé de chiffrement principale"""
        Config = self.env['cour.supreme.config']
        key_b64 = Config.get_param('cour_supreme.encryption.master_key')
        
        if not key_b64:
            raise ValueError("Clé de chiffrement non configurée")
        
        try:
            key_bytes = base64.b64decode(key_b64.encode())
            return Fernet(key_bytes)
        except Exception as e:
            _logger.error(f"Erreur lors de la récupération de la clé de chiffrement: {e}")
            raise

    def encrypt_field(self, value):
        """Chiffre une valeur"""
        if not value:
            return value
        
        try:
            fernet = self._get_encryption_key()
            
            # Convertir en bytes si nécessaire
            if isinstance(value, str):
                value_bytes = value.encode('utf-8')
            elif isinstance(value, (dict, list)):
                value_bytes = json.dumps(value).encode('utf-8')
            else:
                value_bytes = str(value).encode('utf-8')
            
            # Chiffrer
            encrypted_bytes = fernet.encrypt(value_bytes)
            
            # Retourner en base64 pour stockage
            return base64.b64encode(encrypted_bytes).decode('utf-8')
            
        except Exception as e:
            _logger.error(f"Erreur lors du chiffrement: {e}")
            raise

    def decrypt_field(self, encrypted_value):
        """Déchiffre une valeur"""
        if not encrypted_value:
            return encrypted_value
        
        try:
            fernet = self._get_encryption_key()
            
            # Décoder depuis base64
            encrypted_bytes = base64.b64decode(encrypted_value.encode('utf-8'))
            
            # Déchiffrer
            decrypted_bytes = fernet.decrypt(encrypted_bytes)
            
            # Retourner en string
            return decrypted_bytes.decode('utf-8')
            
        except Exception as e:
            _logger.error(f"Erreur lors du déchiffrement: {e}")
            # Retourner la valeur originale en cas d'erreur
            return encrypted_value

    def encrypt_json_field(self, data):
        """Chiffre un champ JSON"""
        if not data:
            return data
        
        try:
            json_str = json.dumps(data, ensure_ascii=False)
            return self.encrypt_field(json_str)
        except Exception as e:
            _logger.error(f"Erreur lors du chiffrement JSON: {e}")
            raise

    def decrypt_json_field(self, encrypted_data):
        """Déchiffre un champ JSON"""
        if not encrypted_data:
            return {}
        
        try:
            decrypted_str = self.decrypt_field(encrypted_data)
            return json.loads(decrypted_str)
        except Exception as e:
            _logger.error(f"Erreur lors du déchiffrement JSON: {e}")
            return {}

    @api.model
    def create_encrypted_field(self, field_name, field_type='char'):
        """Crée un champ chiffré dynamiquement"""
        if field_type == 'char':
            return fields.Char(string=f'{field_name} (chiffré)')
        elif field_type == 'text':
            return fields.Text(string=f'{field_name} (chiffré)')
        elif field_type == 'json':
            return fields.Text(string=f'{field_name} (JSON chiffré)')
        else:
            raise ValueError(f"Type de champ non supporté: {field_type}")

    def _encrypt_sensitive_fields(self, vals, sensitive_fields):
        """Chiffre automatiquement les champs sensibles lors de l'écriture"""
        for field_name in sensitive_fields:
            if field_name in vals and vals[field_name]:
                vals[f"{field_name}_encrypted"] = self.encrypt_field(vals[field_name])
                # Optionnel: supprimer la valeur non chiffrée
                # del vals[field_name]
        return vals

    def _decrypt_sensitive_fields(self, result, sensitive_fields):
        """Déchiffre automatiquement les champs sensibles lors de la lecture"""
        for field_name in sensitive_fields:
            encrypted_field = f"{field_name}_encrypted"
            if encrypted_field in result and result[encrypted_field]:
                result[field_name] = self.decrypt_field(result[encrypted_field])
        return result


class EncryptedField(fields.Field):
    """Champ personnalisé pour le chiffrement automatique"""
    
    def __init__(self, string=None, **kwargs):
        super().__init__(string=string, **kwargs)
        self.encrypted = True

    def convert_to_column(self, value, record, values=None, validate=True):
        """Chiffre automatiquement lors de l'écriture en base"""
        if value and hasattr(record, 'encrypt_field'):
            return record.encrypt_field(value)
        return super().convert_to_column(value, record, values, validate)

    def convert_to_record(self, value, record):
        """Déchiffre automatiquement lors de la lecture depuis la base"""
        if value and hasattr(record, 'decrypt_field'):
            return record.decrypt_field(value)
        return super().convert_to_record(value, record)


class SecureText(EncryptedField, fields.Text):
    """Champ texte chiffré"""
    pass


class SecureChar(EncryptedField, fields.Char):
    """Champ caractère chiffré"""
    pass


# Exemple d'utilisation du mixin
class ExampleSecureModel(models.Model):
    _name = 'cour.supreme.example.secure'
    _inherit = 'cour.supreme.encryption.mixin'
    _description = 'Exemple de modèle sécurisé'

    name = fields.Char('Nom')
    
    # Champs sensibles chiffrés
    sensitive_data = SecureText('Données sensibles')
    secret_info = SecureChar('Information secrète')
    
    # Champ JSON chiffré
    encrypted_config = fields.Text('Configuration chiffrée')
    
    @api.model
    def create(self, vals):
        """Override pour chiffrer automatiquement"""
        sensitive_fields = ['sensitive_data', 'secret_info']
        vals = self._encrypt_sensitive_fields(vals, sensitive_fields)
        
        # Chiffrer le JSON
        if 'config' in vals:
            vals['encrypted_config'] = self.encrypt_json_field(vals['config'])
            del vals['config']
        
        return super().create(vals)

    def write(self, vals):
        """Override pour chiffrer automatiquement"""
        sensitive_fields = ['sensitive_data', 'secret_info']
        vals = self._encrypt_sensitive_fields(vals, sensitive_fields)
        
        # Chiffrer le JSON
        if 'config' in vals:
            vals['encrypted_config'] = self.encrypt_json_field(vals['config'])
            del vals['config']
        
        return super().write(vals)

    def read(self, fields=None, load='_classic_read'):
        """Override pour déchiffrer automatiquement"""
        result = super().read(fields, load)
        
        for record_data in result:
            # Déchiffrer les champs sensibles
            sensitive_fields = ['sensitive_data', 'secret_info']
            record_data = self._decrypt_sensitive_fields(record_data, sensitive_fields)
            
            # Déchiffrer le JSON
            if 'encrypted_config' in record_data and record_data['encrypted_config']:
                record_data['config'] = self.decrypt_json_field(record_data['encrypted_config'])
        
        return result