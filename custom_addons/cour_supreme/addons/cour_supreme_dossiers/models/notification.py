# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from datetime import datetime, timedelta
import logging

_logger = logging.getLogger(__name__)


class DossierNotification(models.Model):
    _name = 'cour.supreme.dossier.notification'
    _description = 'Notification de dossier'
    _inherit = ['mail.thread']
    _order = 'date_creation desc, priorite desc'
    _rec_name = 'objet'

    # Relation avec le dossier
    dossier_id = fields.Many2one(
        'cour.supreme.dossier',
        string='Dossier',
        required=True,
        ondelete='cascade'
    )
    
    # Informations de base
    objet = fields.Char(
        string='Objet',
        required=True,
        help="Objet de la notification"
    )
    
    message = fields.Text(
        string='Message',
        required=True,
        help="Contenu de la notification"
    )
    
    type_notification = fields.Selection([
        ('information', 'Information'),
        ('alerte', 'Alerte'),
        ('echeance', 'Échéance'),
        ('assignation', 'Assignation'),
        ('convocation', 'Convocation'),
        ('decision', 'Décision'),
        ('rappel', 'Rappel'),
        ('urgence', 'Urgence'),
    ], string='Type de notification', required=True, default='information')
    
    priorite = fields.Selection([
        ('basse', 'Basse'),
        ('normale', 'Normale'),
        ('haute', 'Haute'),
        ('critique', 'Critique'),
    ], string='Priorité', required=True, default='normale')
    
    # Destinataires
    destinataire_ids = fields.Many2many(
        'res.users',
        'notification_destinataire_rel',
        'notification_id',
        'user_id',
        string='Destinataires'
    )
    
    partie_ids = fields.Many2many(
        'cour.supreme.dossier.partie',
        'notification_partie_rel',
        'notification_id',
        'partie_id',
        string='Parties concernées'
    )
    
    # Dates
    date_creation = fields.Datetime(
        string='Date de création',
        default=fields.Datetime.now,
        required=True
    )
    
    date_envoi = fields.Datetime(
        string='Date d\'envoi',
        help="Date d'envoi de la notification"
    )
    
    date_echeance = fields.Datetime(
        string='Date d\'échéance',
        help="Date limite pour l'action demandée"
    )
    
    date_lecture = fields.Datetime(
        string='Date de lecture',
        help="Date de première lecture"
    )
    
    # Statut
    statut = fields.Selection([
        ('brouillon', 'Brouillon'),
        ('envoye', 'Envoyé'),
        ('lu', 'Lu'),
        ('traite', 'Traité'),
        ('expire', 'Expiré'),
        ('annule', 'Annulé'),
    ], string='Statut', default='brouillon', tracking=True)
    
    # Canaux de notification
    email = fields.Boolean(
        string='Email',
        default=True,
        help="Envoyer par email"
    )
    
    sms = fields.Boolean(
        string='SMS',
        default=False,
        help="Envoyer par SMS"
    )
    
    notification_interne = fields.Boolean(
        string='Notification interne',
        default=True,
        help="Notification dans l'interface"
    )
    
    # Métadonnées
    expediteur_id = fields.Many2one(
        'res.users',
        string='Expéditeur',
        default=lambda self: self.env.user,
        required=True
    )
    
    automatique = fields.Boolean(
        string='Automatique',
        default=False,
        help="Notification générée automatiquement"
    )
    
    # Champs calculés
    nb_destinataires = fields.Integer(
        string='Nombre de destinataires',
        compute='_compute_nb_destinataires'
    )
    
    nb_parties = fields.Integer(
        string='Nombre de parties',
        compute='_compute_nb_parties'
    )
    
    delai_echeance = fields.Integer(
        string='Délai avant échéance (heures)',
        compute='_compute_delai_echeance'
    )
    
    expire = fields.Boolean(
        string='Expiré',
        compute='_compute_expire'
    )
    
    # Métadonnées système
    active = fields.Boolean(
        string='Actif',
        default=True
    )

    @api.depends('destinataire_ids')
    def _compute_nb_destinataires(self):
        """Calcule le nombre de destinataires"""
        for notification in self:
            notification.nb_destinataires = len(notification.destinataire_ids)

    @api.depends('partie_ids')
    def _compute_nb_parties(self):
        """Calcule le nombre de parties"""
        for notification in self:
            notification.nb_parties = len(notification.partie_ids)

    @api.depends('date_echeance')
    def _compute_delai_echeance(self):
        """Calcule le délai avant échéance"""
        for notification in self:
            if notification.date_echeance:
                delta = notification.date_echeance - fields.Datetime.now()
                notification.delai_echeance = int(delta.total_seconds() / 3600)
            else:
                notification.delai_echeance = 0

    @api.depends('date_echeance')
    def _compute_expire(self):
        """Détermine si la notification est expirée"""
        for notification in self:
            if notification.date_echeance:
                notification.expire = notification.date_echeance < fields.Datetime.now()
            else:
                notification.expire = False

    @api.constrains('date_echeance', 'date_creation')
    def _check_dates(self):
        """Valide la cohérence des dates"""
        for notification in self:
            if notification.date_echeance and notification.date_creation:
                if notification.date_echeance <= notification.date_creation:
                    raise ValidationError(_("La date d'échéance doit être postérieure à la date de création"))

    @api.model
    def create(self, vals):
        """Override pour créer une action dans le dossier"""
        notification = super().create(vals)
        
        # Créer une action dans le dossier
        if notification.dossier_id:
            notification.dossier_id._create_action(
                'notification',
                f"Notification créée: {notification.objet}"
            )
        
        return notification

    def action_envoyer(self):
        """Action d'envoi de la notification"""
        for notification in self:
            if notification.statut != 'brouillon':
                continue
            
            # Envoyer selon les canaux sélectionnés
            if notification.email:
                notification._send_email()
            
            if notification.sms:
                notification._send_sms()
            
            if notification.notification_interne:
                notification._send_internal_notification()
            
            notification.write({
                'statut': 'envoye',
                'date_envoi': fields.Datetime.now()
            })

    def _send_email(self):
        """Envoie la notification par email"""
        self.ensure_one()
        
        if not self.destinataire_ids:
            return
        
        # Préparer le template d'email
        template_values = {
            'subject': f"[Cour Suprême] {self.objet}",
            'body_html': self._get_email_body(),
            'email_to': ','.join(self.destinataire_ids.mapped('email')),
        }
        
        # Envoyer l'email
        try:
            mail = self.env['mail.mail'].create(template_values)
            mail.send()
            _logger.info(f"Email envoyé pour notification {self.id}")
        except Exception as e:
            _logger.error(f"Erreur envoi email notification {self.id}: {e}")

    def _send_sms(self):
        """Envoie la notification par SMS"""
        self.ensure_one()
        
        # Implémentation SMS (nécessite un module SMS)
        _logger.info(f"SMS notification {self.id} - Fonctionnalité à implémenter")

    def _send_internal_notification(self):
        """Envoie la notification interne"""
        self.ensure_one()
        
        for user in self.destinataire_ids:
            # Créer une activité pour l'utilisateur
            self.env['mail.activity'].create({
                'activity_type_id': self.env.ref('mail.mail_activity_data_todo').id,
                'summary': self.objet,
                'note': self.message,
                'res_id': self.dossier_id.id,
                'res_model_id': self.env.ref('cour_supreme_dossiers.model_cour_supreme_dossier').id,
                'user_id': user.id,
                'date_deadline': self.date_echeance.date() if self.date_echeance else fields.Date.today(),
            })

    def _get_email_body(self):
        """Génère le corps de l'email"""
        return f"""
        <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
            <div style="background-color: #1e3a8a; color: white; padding: 20px; text-align: center;">
                <h1>Cour Suprême du Sénégal</h1>
                <h2>{self.objet}</h2>
            </div>
            
            <div style="padding: 20px; background-color: #f8f9fa;">
                <h3>Dossier: {self.dossier_id.numero}</h3>
                <p><strong>Objet du dossier:</strong> {self.dossier_id.objet}</p>
                <p><strong>Chambre:</strong> {self.dossier_id.chambre}</p>
                <p><strong>Type:</strong> {self.dossier_id.type_dossier}</p>
            </div>
            
            <div style="padding: 20px;">
                <h3>Message:</h3>
                <p>{self.message}</p>
                
                {f'<p><strong>Échéance:</strong> {self.date_echeance.strftime("%d/%m/%Y à %H:%M")}</p>' if self.date_echeance else ''}
            </div>
            
            <div style="background-color: #e9ecef; padding: 15px; text-align: center; font-size: 12px;">
                <p>Cette notification a été générée automatiquement par le système de gestion de la Cour Suprême du Sénégal.</p>
                <p>Merci de ne pas répondre à cet email.</p>
            </div>
        </div>
        """

    def action_marquer_lu(self):
        """Action pour marquer comme lu"""
        for notification in self:
            if notification.statut == 'envoye':
                notification.write({
                    'statut': 'lu',
                    'date_lecture': fields.Datetime.now()
                })

    def action_marquer_traite(self):
        """Action pour marquer comme traité"""
        for notification in self:
            if notification.statut in ['envoye', 'lu']:
                notification.write({'statut': 'traite'})

    def action_annuler(self):
        """Action pour annuler la notification"""
        for notification in self:
            if notification.statut in ['brouillon', 'envoye']:
                notification.write({'statut': 'annule'})

    @api.model
    def create_automatic_notification(self, dossier_id, type_notification, objet, message, **kwargs):
        """Crée une notification automatique"""
        vals = {
            'dossier_id': dossier_id,
            'type_notification': type_notification,
            'objet': objet,
            'message': message,
            'automatique': True,
            'statut': 'brouillon',
        }
        
        # Ajouter les paramètres optionnels
        for key, value in kwargs.items():
            if key in self._fields:
                vals[key] = value
        
        notification = self.create(vals)
        
        # Envoyer automatiquement si demandé
        if kwargs.get('auto_send', False):
            notification.action_envoyer()
        
        return notification

    @api.model
    def check_echeances(self):
        """Vérifie les échéances et crée des notifications"""
        # Rechercher les dossiers avec échéance proche
        dossiers = self.env['cour.supreme.dossier'].search([
            ('statut', 'not in', ['archive', 'radie', 'juge', 'notifie']),
            ('date_echeance', '!=', False)
        ])
        
        Config = self.env['cour.supreme.config']
        
        # Délais d'alerte
        alerte_precoce = Config.get_param('cour_supreme.alerte.alerte_precoce', 30)
        alerte_normale = Config.get_param('cour_supreme.alerte.alerte_normale', 15)
        alerte_urgente = Config.get_param('cour_supreme.alerte.alerte_urgente', 7)
        alerte_critique = Config.get_param('cour_supreme.alerte.alerte_critique', 3)
        
        for dossier in dossiers:
            delai_restant = dossier.delai_restant
            
            # Déterminer le type d'alerte
            if delai_restant <= alerte_critique:
                priorite = 'critique'
                type_notif = 'urgence'
            elif delai_restant <= alerte_urgente:
                priorite = 'haute'
                type_notif = 'alerte'
            elif delai_restant <= alerte_normale:
                priorite = 'normale'
                type_notif = 'echeance'
            elif delai_restant <= alerte_precoce:
                priorite = 'basse'
                type_notif = 'information'
            else:
                continue
            
            # Vérifier si une notification similaire n'existe pas déjà
            existing = self.search([
                ('dossier_id', '=', dossier.id),
                ('type_notification', '=', type_notif),
                ('statut', 'in', ['brouillon', 'envoye']),
                ('date_creation', '>=', fields.Datetime.now() - timedelta(days=1))
            ])
            
            if existing:
                continue
            
            # Créer la notification
            self.create_automatic_notification(
                dossier_id=dossier.id,
                type_notification=type_notif,
                objet=f"Échéance dossier {dossier.numero}",
                message=f"Le dossier {dossier.numero} arrive à échéance dans {delai_restant} jours.",
                priorite=priorite,
                date_echeance=dossier.date_echeance,
                destinataire_ids=[(6, 0, [dossier.magistrat_rapporteur_id.id] if dossier.magistrat_rapporteur_id else [])],
                auto_send=True
            )

    def name_get(self):
        """Affichage personnalisé du nom"""
        result = []
        for notification in self:
            name = f"[{notification.type_notification.upper()}] {notification.objet}"
            if notification.priorite in ['haute', 'critique']:
                name = f"🔴 {name}"
            elif notification.priorite == 'normale':
                name = f"🟡 {name}"
            result.append((notification.id, name))
        return result