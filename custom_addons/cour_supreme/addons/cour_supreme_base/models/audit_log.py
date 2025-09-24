# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import AccessError
import json
import logging

_logger = logging.getLogger(__name__)


class AuditLog(models.Model):
    _name = 'cour.supreme.audit.log'
    _description = 'Journal d\'audit de la Cour Suprême'
    _order = 'create_date desc'
    _rec_name = 'action'

    # Informations de base
    action = fields.Char(
        string='Action',
        required=True,
        help="Description de l'action effectuée"
    )
    model = fields.Char(
        string='Modèle',
        required=True,
        help="Nom du modèle Odoo concerné"
    )
    res_id = fields.Integer(
        string='ID de l\'enregistrement',
        help="ID de l'enregistrement concerné"
    )
    res_name = fields.Char(
        string='Nom de l\'enregistrement',
        help="Nom de l'enregistrement concerné"
    )
    
    # Utilisateur et session
    user_id = fields.Many2one(
        'res.users',
        string='Utilisateur',
        required=True,
        default=lambda self: self.env.user,
        help="Utilisateur ayant effectué l'action"
    )
    session_id = fields.Char(
        string='ID de session',
        help="Identifiant de la session utilisateur"
    )
    ip_address = fields.Char(
        string='Adresse IP',
        help="Adresse IP de l'utilisateur"
    )
    user_agent = fields.Text(
        string='User Agent',
        help="Informations sur le navigateur/client"
    )
    
    # Détails de l'action
    operation_type = fields.Selection([
        ('create', 'Création'),
        ('write', 'Modification'),
        ('unlink', 'Suppression'),
        ('read', 'Lecture'),
        ('action', 'Action'),
        ('login', 'Connexion'),
        ('logout', 'Déconnexion'),
        ('export', 'Export'),
        ('import', 'Import')
    ], string='Type d\'opération', required=True)
    
    # Données modifiées
    old_values = fields.Text(
        string='Anciennes valeurs',
        help="Valeurs avant modification (format JSON)"
    )
    new_values = fields.Text(
        string='Nouvelles valeurs',
        help="Valeurs après modification (format JSON)"
    )
    changed_fields = fields.Text(
        string='Champs modifiés',
        help="Liste des champs modifiés"
    )
    
    # Métadonnées
    date = fields.Datetime(
        string='Date et heure',
        default=fields.Datetime.now,
        required=True,
        help="Date et heure de l'action"
    )
    duration = fields.Float(
        string='Durée (ms)',
        help="Durée d'exécution de l'action en millisecondes"
    )
    success = fields.Boolean(
        string='Succès',
        default=True,
        help="Indique si l'action s'est déroulée avec succès"
    )
    error_message = fields.Text(
        string='Message d\'erreur',
        help="Message d'erreur en cas d'échec"
    )
    
    # Classification
    category = fields.Selection([
        ('security', 'Sécurité'),
        ('data', 'Données'),
        ('system', 'Système'),
        ('user', 'Utilisateur'),
        ('judicial', 'Judiciaire')
    ], string='Catégorie', default='data')
    
    severity = fields.Selection([
        ('low', 'Faible'),
        ('medium', 'Moyenne'),
        ('high', 'Élevée'),
        ('critical', 'Critique')
    ], string='Sévérité', default='low')
    
    # Champs calculés
    display_name_computed = fields.Char(
        string='Nom d\'affichage',
        compute='_compute_display_name',
        help="Nom d'affichage formaté pour l'audit"
    )
    
    @api.depends('action', 'model', 'user_id', 'date')
    def _compute_display_name(self):
        """Calcule le nom d'affichage de l'entrée d'audit"""
        for log in self:
            user_name = log.user_id.name if log.user_id else 'Système'
            date_str = log.date.strftime('%d/%m/%Y %H:%M') if log.date else ''
            log.display_name_computed = f"{log.action} - {user_name} - {date_str}"

    @api.model
    def create(self, vals):
        """Override pour empêcher la modification des logs d'audit"""
        # Seuls les utilisateurs système peuvent créer des logs
        if not self.env.is_superuser() and not self._context.get('audit_log_creation'):
            raise AccessError(_("Vous n'êtes pas autorisé à créer des entrées d'audit"))
        return super().create(vals)

    def write(self, vals):
        """Override pour empêcher la modification des logs d'audit"""
        raise AccessError(_("Les entrées d'audit ne peuvent pas être modifiées"))

    def unlink(self):
        """Override pour empêcher la suppression des logs d'audit"""
        if not self.env.is_superuser():
            raise AccessError(_("Les entrées d'audit ne peuvent pas être supprimées"))
        return super().unlink()

    @api.model
    def log_action(self, action, model, res_id=None, res_name=None, 
                   operation_type='action', old_values=None, new_values=None,
                   category='data', severity='low', **kwargs):
        """Méthode utilitaire pour créer une entrée d'audit"""
        
        # Récupération des informations de session
        request = getattr(self.env, 'request', None)
        session_id = None
        ip_address = None
        user_agent = None
        
        if request:
            session_id = getattr(request.session, 'sid', None)
            ip_address = request.httprequest.environ.get('REMOTE_ADDR')
            user_agent = request.httprequest.environ.get('HTTP_USER_AGENT')
        
        # Préparation des valeurs
        vals = {
            'action': action,
            'model': model,
            'res_id': res_id,
            'res_name': res_name,
            'operation_type': operation_type,
            'category': category,
            'severity': severity,
            'session_id': session_id,
            'ip_address': ip_address,
            'user_agent': user_agent,
        }
        
        # Ajout des valeurs modifiées
        if old_values:
            vals['old_values'] = json.dumps(old_values, ensure_ascii=False, default=str)
        if new_values:
            vals['new_values'] = json.dumps(new_values, ensure_ascii=False, default=str)
        
        # Calcul des champs modifiés
        if old_values and new_values:
            changed = []
            for field in new_values:
                if field in old_values and old_values[field] != new_values[field]:
                    changed.append(field)
            vals['changed_fields'] = ', '.join(changed)
        
        # Ajout des kwargs
        vals.update(kwargs)
        
        try:
            # Création avec contexte spécial pour bypasser les restrictions
            return self.with_context(audit_log_creation=True).create(vals)
        except Exception as e:
            _logger.error(f"Erreur lors de la création du log d'audit: {e}")
            return False

    @api.model
    def log_security_event(self, event, details=None, severity='medium'):
        """Log spécifique pour les événements de sécurité"""
        return self.log_action(
            action=f"Événement de sécurité: {event}",
            model='res.users',
            res_id=self.env.user.id,
            res_name=self.env.user.name,
            operation_type='action',
            category='security',
            severity=severity,
            new_values={'details': details} if details else None
        )

    @api.model
    def log_judicial_action(self, action, model, res_id, res_name=None, details=None):
        """Log spécifique pour les actions judiciaires"""
        return self.log_action(
            action=f"Action judiciaire: {action}",
            model=model,
            res_id=res_id,
            res_name=res_name,
            operation_type='action',
            category='judicial',
            severity='high',
            new_values={'details': details} if details else None
        )

    @api.model
    def cleanup_old_logs(self, days=365):
        """Nettoie les anciens logs d'audit (à exécuter via cron)"""
        if not self.env.is_superuser():
            raise AccessError(_("Seul le superutilisateur peut nettoyer les logs"))
        
        cutoff_date = fields.Datetime.now() - timedelta(days=days)
        old_logs = self.search([('date', '<', cutoff_date)])
        
        if old_logs:
            count = len(old_logs)
            old_logs.unlink()
            _logger.info(f"Nettoyage des logs d'audit: {count} entrées supprimées")
            return count
        return 0

    def action_view_related_record(self):
        """Action pour voir l'enregistrement lié"""
        self.ensure_one()
        if not self.model or not self.res_id:
            return False
        
        return {
            'type': 'ir.actions.act_window',
            'name': _('Enregistrement lié'),
            'res_model': self.model,
            'res_id': self.res_id,
            'view_mode': 'form',
            'target': 'current',
        }

    @api.model
    def get_user_activity_stats(self, user_id, days=30):
        """Retourne les statistiques d'activité d'un utilisateur"""
        start_date = fields.Datetime.now() - timedelta(days=days)
        
        domain = [
            ('user_id', '=', user_id),
            ('date', '>=', start_date)
        ]
        
        logs = self.search(domain)
        
        stats = {
            'total_actions': len(logs),
            'by_operation': {},
            'by_category': {},
            'by_day': {},
            'last_activity': logs[0].date if logs else None
        }
        
        for log in logs:
            # Par type d'opération
            op_type = log.operation_type
            stats['by_operation'][op_type] = stats['by_operation'].get(op_type, 0) + 1
            
            # Par catégorie
            category = log.category
            stats['by_category'][category] = stats['by_category'].get(category, 0) + 1
            
            # Par jour
            day = log.date.date().isoformat()
            stats['by_day'][day] = stats['by_day'].get(day, 0) + 1
        
        return stats