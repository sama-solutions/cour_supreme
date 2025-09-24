# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
import json
import logging

_logger = logging.getLogger(__name__)


class CourSupremeConfig(models.Model):
    _name = 'cour.supreme.config'
    _description = 'Configuration générale de la Cour Suprême'
    _rec_name = 'key'
    _order = 'module, key'

    key = fields.Char(
        string='Clé de configuration',
        required=True,
        index=True,
        help="Clé unique pour identifier le paramètre de configuration"
    )
    value = fields.Text(
        string='Valeur',
        help="Valeur du paramètre de configuration"
    )
    type = fields.Selection([
        ('string', 'Chaîne de caractères'),
        ('integer', 'Entier'),
        ('float', 'Décimal'),
        ('boolean', 'Booléen'),
        ('json', 'JSON'),
        ('date', 'Date'),
        ('datetime', 'Date et heure')
    ], string='Type de données', required=True, default='string')
    
    description = fields.Text(
        string='Description',
        help="Description du paramètre de configuration"
    )
    module = fields.Char(
        string='Module',
        required=True,
        help="Module propriétaire de ce paramètre"
    )
    active = fields.Boolean(
        string='Actif',
        default=True,
        help="Indique si ce paramètre est actif"
    )
    
    # Champs calculés pour affichage
    display_value = fields.Char(
        string='Valeur affichée',
        compute='_compute_display_value',
        help="Valeur formatée pour l'affichage"
    )
    
    _sql_constraints = [
        ('unique_key', 'UNIQUE(key)', 'La clé de configuration doit être unique'),
    ]

    @api.depends('value', 'type')
    def _compute_display_value(self):
        """Calcule la valeur formatée pour l'affichage"""
        for config in self:
            if not config.value:
                config.display_value = ''
                continue
                
            try:
                if config.type == 'boolean':
                    config.display_value = 'Oui' if config.value.lower() == 'true' else 'Non'
                elif config.type == 'json':
                    # Formatage JSON pour l'affichage
                    json_data = json.loads(config.value)
                    config.display_value = json.dumps(json_data, indent=2, ensure_ascii=False)
                else:
                    config.display_value = config.value
            except (json.JSONDecodeError, ValueError):
                config.display_value = config.value

    @api.constrains('value', 'type')
    def _check_value_type(self):
        """Valide que la valeur correspond au type défini"""
        for config in self:
            if not config.value:
                continue
                
            try:
                if config.type == 'integer':
                    int(config.value)
                elif config.type == 'float':
                    float(config.value)
                elif config.type == 'boolean':
                    if config.value.lower() not in ('true', 'false'):
                        raise ValueError()
                elif config.type == 'json':
                    json.loads(config.value)
                elif config.type == 'date':
                    fields.Date.from_string(config.value)
                elif config.type == 'datetime':
                    fields.Datetime.from_string(config.value)
            except (ValueError, json.JSONDecodeError):
                raise ValidationError(
                    _("La valeur '%s' n'est pas valide pour le type '%s'") % 
                    (config.value, config.type)
                )

    @api.model
    def get_param(self, key, default=None):
        """Récupère la valeur d'un paramètre de configuration"""
        config = self.search([('key', '=', key), ('active', '=', True)], limit=1)
        if not config:
            return default
            
        try:
            if config.type == 'integer':
                return int(config.value)
            elif config.type == 'float':
                return float(config.value)
            elif config.type == 'boolean':
                return config.value.lower() == 'true'
            elif config.type == 'json':
                return json.loads(config.value)
            elif config.type == 'date':
                return fields.Date.from_string(config.value)
            elif config.type == 'datetime':
                return fields.Datetime.from_string(config.value)
            else:
                return config.value
        except (ValueError, json.JSONDecodeError):
            _logger.warning(f"Erreur lors de la conversion de la valeur pour la clé {key}")
            return default

    @api.model
    def set_param(self, key, value, param_type='string', description=None, module='cour_supreme_base'):
        """Définit la valeur d'un paramètre de configuration"""
        config = self.search([('key', '=', key)], limit=1)
        
        # Conversion de la valeur selon le type
        if param_type == 'boolean':
            str_value = 'true' if value else 'false'
        elif param_type == 'json':
            str_value = json.dumps(value, ensure_ascii=False)
        elif param_type in ('date', 'datetime'):
            str_value = str(value) if value else ''
        else:
            str_value = str(value) if value is not None else ''
        
        vals = {
            'key': key,
            'value': str_value,
            'type': param_type,
            'module': module,
            'active': True
        }
        
        if description:
            vals['description'] = description
            
        if config:
            config.write(vals)
        else:
            self.create(vals)
        
        return True

    def write(self, vals):
        """Override pour logger les modifications de configuration"""
        result = super().write(vals)
        
        for config in self:
            if 'value' in vals:
                _logger.info(
                    f"Configuration modifiée - Clé: {config.key}, "
                    f"Ancienne valeur: {config.value}, "
                    f"Nouvelle valeur: {vals['value']}, "
                    f"Utilisateur: {self.env.user.name}"
                )
        
        return result

    @api.model
    def create(self, vals):
        """Override pour logger les créations de configuration"""
        result = super().create(vals)
        
        _logger.info(
            f"Configuration créée - Clé: {result.key}, "
            f"Valeur: {result.value}, "
            f"Utilisateur: {self.env.user.name}"
        )
        
        return result