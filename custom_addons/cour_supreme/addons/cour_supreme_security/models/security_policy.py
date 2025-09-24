# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
import json
import re


class SecurityPolicy(models.Model):
    _name = 'cour.supreme.security.policy'
    _description = 'Politique de Sécurité'
    _order = 'type, sequence, name'
    _rec_name = 'name'

    name = fields.Char(
        string='Nom de la politique',
        required=True,
        help="Nom descriptif de la politique de sécurité"
    )
    
    type = fields.Selection([
        ('password', 'Mot de passe'),
        ('session', 'Session'),
        ('api', 'API'),
        ('monitoring', 'Surveillance'),
        ('encryption', 'Chiffrement'),
        ('access', 'Contrôle d\'accès')
    ], string='Type de politique', required=True)
    
    description = fields.Text(
        string='Description',
        help="Description détaillée de la politique"
    )
    
    rules = fields.Text(
        string='Règles (JSON)',
        help="Règles de la politique au format JSON"
    )
    
    rules_display = fields.Text(
        string='Règles formatées',
        compute='_compute_rules_display',
        help="Affichage formaté des règles"
    )
    
    sequence = fields.Integer(
        string='Séquence',
        default=10,
        help="Ordre d'application des politiques"
    )
    
    active = fields.Boolean(
        string='Actif',
        default=True,
        help="Indique si cette politique est active"
    )
    
    # Métadonnées
    last_applied = fields.Datetime(
        string='Dernière application',
        help="Date de dernière application de la politique"
    )
    
    violations_count = fields.Integer(
        string='Nombre de violations',
        default=0,
        help="Nombre de violations détectées"
    )
    
    @api.depends('rules')
    def _compute_rules_display(self):
        """Formate les règles pour l'affichage"""
        for policy in self:
            if policy.rules:
                try:
                    rules_dict = json.loads(policy.rules)
                    formatted = []
                    for key, value in rules_dict.items():
                        formatted.append(f"• {key}: {value}")
                    policy.rules_display = '\n'.join(formatted)
                except (json.JSONDecodeError, TypeError):
                    policy.rules_display = policy.rules
            else:
                policy.rules_display = ''

    @api.constrains('rules')
    def _check_rules_format(self):
        """Valide le format JSON des règles"""
        for policy in self:
            if policy.rules:
                try:
                    json.loads(policy.rules)
                except json.JSONDecodeError:
                    raise ValidationError(_("Les règles doivent être au format JSON valide"))

    @api.model
    def create(self, vals):
        """Override pour formater les règles"""
        if 'rules' in vals and isinstance(vals['rules'], dict):
            vals['rules'] = json.dumps(vals['rules'], indent=2)
        return super().create(vals)

    def write(self, vals):
        """Override pour formater les règles"""
        if 'rules' in vals and isinstance(vals['rules'], dict):
            vals['rules'] = json.dumps(vals['rules'], indent=2)
        return super().write(vals)

    def get_rules_dict(self):
        """Retourne les règles sous forme de dictionnaire"""
        self.ensure_one()
        if self.rules:
            try:
                return json.loads(self.rules)
            except json.JSONDecodeError:
                return {}
        return {}

    def apply_policy(self):
        """Applique la politique de sécurité"""
        self.ensure_one()
        
        if not self.active:
            return False
        
        rules = self.get_rules_dict()
        
        if self.type == 'password':
            return self._apply_password_policy(rules)
        elif self.type == 'session':
            return self._apply_session_policy(rules)
        elif self.type == 'api':
            return self._apply_api_policy(rules)
        elif self.type == 'monitoring':
            return self._apply_monitoring_policy(rules)
        
        return True

    def _apply_password_policy(self, rules):
        """Applique la politique de mot de passe"""
        Config = self.env['cour.supreme.config']
        
        # Mettre à jour les paramètres de configuration
        if 'min_length' in rules:
            Config.set_param('cour_supreme.password.min_length', str(rules['min_length']))
        
        if 'require_complexity' in rules:
            Config.set_param('cour_supreme.password.complexity', str(rules.get('require_complexity', True)).lower())
        
        if 'history_check' in rules:
            Config.set_param('cour_supreme.password.history', str(rules['history_check']))
        
        self.last_applied = fields.Datetime.now()
        return True

    def _apply_session_policy(self, rules):
        """Applique la politique de session"""
        Config = self.env['cour.supreme.config']
        
        if 'timeout' in rules:
            Config.set_param('cour_supreme.session.timeout', str(rules['timeout']))
        
        if 'max_concurrent' in rules:
            Config.set_param('cour_supreme.session.max_concurrent', str(rules['max_concurrent']))
        
        if 'secure_cookies' in rules:
            Config.set_param('cour_supreme.session.secure_cookies', str(rules['secure_cookies']).lower())
        
        self.last_applied = fields.Datetime.now()
        return True

    def _apply_api_policy(self, rules):
        """Applique la politique API"""
        Config = self.env['cour.supreme.config']
        
        if 'rate_limit' in rules:
            Config.set_param('cour_supreme.api.rate_limit', str(rules['rate_limit']))
        
        if 'token_expiry' in rules:
            Config.set_param('cour_supreme.api.token_expiry', str(rules['token_expiry']))
        
        if 'cors_enabled' in rules:
            Config.set_param('cour_supreme.api.cors_enabled', str(rules['cors_enabled']).lower())
        
        self.last_applied = fields.Datetime.now()
        return True

    def _apply_monitoring_policy(self, rules):
        """Applique la politique de surveillance"""
        Config = self.env['cour.supreme.config']
        
        if 'failed_login_threshold' in rules:
            Config.set_param('cour_supreme.monitoring.failed_login_threshold', str(rules['failed_login_threshold']))
        
        if 'lockout_duration' in rules:
            Config.set_param('cour_supreme.monitoring.lockout_duration', str(rules['lockout_duration']))
        
        self.last_applied = fields.Datetime.now()
        return True

    def validate_password(self, password):
        """Valide un mot de passe selon la politique"""
        if self.type != 'password' or not self.active:
            return True, ""
        
        rules = self.get_rules_dict()
        errors = []
        
        # Longueur minimale
        min_length = rules.get('min_length', 8)
        if len(password) < min_length:
            errors.append(f"Le mot de passe doit contenir au moins {min_length} caractères")
        
        # Complexité
        if rules.get('require_uppercase', False) and not re.search(r'[A-Z]', password):
            errors.append("Le mot de passe doit contenir au moins une majuscule")
        
        if rules.get('require_lowercase', False) and not re.search(r'[a-z]', password):
            errors.append("Le mot de passe doit contenir au moins une minuscule")
        
        if rules.get('require_numbers', False) and not re.search(r'\d', password):
            errors.append("Le mot de passe doit contenir au moins un chiffre")
        
        if rules.get('require_symbols', False) and not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            errors.append("Le mot de passe doit contenir au moins un caractère spécial")
        
        # Motifs interdits
        forbidden_patterns = rules.get('forbidden_patterns', [])
        for pattern in forbidden_patterns:
            if pattern.lower() in password.lower():
                errors.append(f"Le mot de passe ne doit pas contenir '{pattern}'")
        
        return len(errors) == 0, '\n'.join(errors)

    def check_violation(self, context):
        """Vérifie s'il y a violation de la politique"""
        self.ensure_one()
        
        if not self.active:
            return False
        
        # Incrémenter le compteur de violations si nécessaire
        # La logique dépend du type de politique et du contexte
        
        return False

    @api.model
    def get_active_policies(self, policy_type=None):
        """Retourne les politiques actives"""
        domain = [('active', '=', True)]
        if policy_type:
            domain.append(('type', '=', policy_type))
        
        return self.search(domain, order='sequence, name')

    def action_apply_all_policies(self):
        """Action pour appliquer toutes les politiques actives"""
        policies = self.get_active_policies()
        success_count = 0
        
        for policy in policies:
            if policy.apply_policy():
                success_count += 1
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Politiques appliquées'),
                'message': _('%d politiques ont été appliquées avec succès') % success_count,
                'type': 'success',
            }
        }