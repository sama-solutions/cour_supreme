# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from datetime import datetime


class DossierAction(models.Model):
    _name = 'cour.supreme.dossier.action'
    _description = 'Action sur le dossier'
    _order = 'date_action desc, id desc'
    _rec_name = 'description'

    # Relation avec le dossier
    dossier_id = fields.Many2one(
        'cour.supreme.dossier',
        string='Dossier',
        required=True,
        ondelete='cascade'
    )
    
    # Informations de l'action
    type_action = fields.Selection([
        ('creation', 'Création'),
        ('enregistrement', 'Enregistrement'),
        ('verification', 'Vérification'),
        ('recevabilite', 'Déclaration de recevabilité'),
        ('irrecevabilite', 'Déclaration d\'irrecevabilité'),
        ('assignation', 'Assignation'),
        ('changement_statut', 'Changement de statut'),
        ('instruction', 'Début d\'instruction'),
        ('delibere', 'Mise en délibéré'),
        ('decision', 'Rendu de décision'),
        ('notification', 'Notification'),
        ('archivage', 'Archivage'),
        ('ajout_partie', 'Ajout de partie'),
        ('modification_partie', 'Modification de partie'),
        ('ajout_piece', 'Ajout de pièce'),
        ('modification_piece', 'Modification de pièce'),
        ('validation_piece', 'Validation de pièce'),
        ('depot_piece', 'Dépôt de pièce'),
        ('commentaire', 'Commentaire'),
        ('autre', 'Autre'),
    ], string='Type d\'action', required=True)
    
    description = fields.Text(
        string='Description',
        required=True,
        help="Description détaillée de l'action"
    )
    
    date_action = fields.Datetime(
        string='Date de l\'action',
        default=fields.Datetime.now,
        required=True
    )
    
    # Utilisateur et contexte
    user_id = fields.Many2one(
        'res.users',
        string='Utilisateur',
        required=True,
        default=lambda self: self.env.user
    )
    
    ip_address = fields.Char(
        string='Adresse IP',
        help="Adresse IP de l'utilisateur"
    )
    
    user_agent = fields.Char(
        string='User Agent',
        help="Navigateur utilisé"
    )
    
    # Métadonnées de l'action
    duree_action = fields.Float(
        string='Durée (secondes)',
        help="Durée de l'action en secondes"
    )
    
    statut_avant = fields.Char(
        string='Statut avant',
        help="Statut du dossier avant l'action"
    )
    
    statut_apres = fields.Char(
        string='Statut après',
        help="Statut du dossier après l'action"
    )
    
    # Informations complémentaires
    details = fields.Text(
        string='Détails techniques',
        help="Détails techniques de l'action (JSON)"
    )
    
    commentaire_utilisateur = fields.Text(
        string='Commentaire utilisateur',
        help="Commentaire ajouté par l'utilisateur"
    )
    
    # Références
    objet_reference = fields.Char(
        string='Objet de référence',
        help="Référence vers l'objet modifié (ex: partie, pièce)"
    )
    
    objet_id = fields.Integer(
        string='ID de l\'objet',
        help="ID de l'objet modifié"
    )
    
    # Champs calculés
    duree_depuis_creation = fields.Char(
        string='Depuis la création',
        compute='_compute_duree_depuis_creation',
        help="Temps écoulé depuis la création du dossier"
    )
    
    type_action_display = fields.Char(
        string='Type d\'action (affichage)',
        compute='_compute_type_action_display'
    )
    
    # Métadonnées système
    active = fields.Boolean(
        string='Actif',
        default=True
    )

    @api.depends('date_action', 'dossier_id.date_creation')
    def _compute_duree_depuis_creation(self):
        """Calcule la durée depuis la création du dossier"""
        for action in self:
            if action.date_action and action.dossier_id.date_creation:
                delta = action.date_action - action.dossier_id.date_creation
                
                days = delta.days
                hours, remainder = divmod(delta.seconds, 3600)
                minutes, _ = divmod(remainder, 60)
                
                if days > 0:
                    action.duree_depuis_creation = f"{days}j {hours}h {minutes}m"
                elif hours > 0:
                    action.duree_depuis_creation = f"{hours}h {minutes}m"
                else:
                    action.duree_depuis_creation = f"{minutes}m"
            else:
                action.duree_depuis_creation = ""

    @api.depends('type_action')
    def _compute_type_action_display(self):
        """Formate le type d'action pour l'affichage"""
        for action in self:
            if action.type_action:
                type_labels = dict(self._fields['type_action'].selection)
                action.type_action_display = type_labels.get(action.type_action, action.type_action)
            else:
                action.type_action_display = ""

    @api.model
    def create(self, vals):
        """Override pour capturer les métadonnées"""
        # Capturer l'IP et User-Agent si disponibles
        request = getattr(self.env, 'request', None)
        if request:
            vals['ip_address'] = request.httprequest.environ.get('REMOTE_ADDR')
            vals['user_agent'] = request.httprequest.environ.get('HTTP_USER_AGENT')
        
        return super().create(vals)

    @api.model
    def log_action(self, dossier_id, type_action, description, **kwargs):
        """Méthode utilitaire pour logger une action"""
        vals = {
            'dossier_id': dossier_id,
            'type_action': type_action,
            'description': description,
        }
        
        # Ajouter les paramètres optionnels
        for key, value in kwargs.items():
            if key in self._fields:
                vals[key] = value
        
        return self.create(vals)

    def action_view_dossier(self):
        """Action pour voir le dossier associé"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Dossier'),
            'res_model': 'cour.supreme.dossier',
            'res_id': self.dossier_id.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_add_comment(self):
        """Action pour ajouter un commentaire"""
        return {
            'type': 'ir.actions.act_window',
            'name': _('Ajouter un commentaire'),
            'res_model': 'cour.supreme.action.comment.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_action_ids': [(6, 0, self.ids)]},
        }

    @api.model
    def get_actions_by_type(self, dossier_id, type_action):
        """Retourne les actions d'un type donné pour un dossier"""
        return self.search([
            ('dossier_id', '=', dossier_id),
            ('type_action', '=', type_action),
            ('active', '=', True)
        ])

    @api.model
    def get_timeline_data(self, dossier_id):
        """Retourne les données pour la timeline du dossier"""
        actions = self.search([
            ('dossier_id', '=', dossier_id),
            ('active', '=', True)
        ])
        
        timeline_data = []
        for action in actions:
            # Déterminer la couleur selon le type d'action
            color_map = {
                'creation': '#28a745',           # Vert
                'enregistrement': '#007bff',     # Bleu
                'verification': '#ffc107',       # Jaune
                'recevabilite': '#28a745',       # Vert
                'irrecevabilite': '#dc3545',     # Rouge
                'assignation': '#17a2b8',        # Cyan
                'instruction': '#6f42c1',        # Violet
                'delibere': '#fd7e14',           # Orange
                'decision': '#28a745',           # Vert
                'notification': '#20c997',       # Teal
                'archivage': '#6c757d',          # Gris
                'ajout_piece': '#007bff',        # Bleu
                'validation_piece': '#28a745',   # Vert
            }
            
            timeline_data.append({
                'id': action.id,
                'date': action.date_action.isoformat(),
                'type': action.type_action,
                'title': action.type_action_display,
                'description': action.description,
                'user': action.user_id.name,
                'color': color_map.get(action.type_action, '#6c757d'),
                'duration': action.duree_depuis_creation,
            })
        
        return timeline_data

    @api.model
    def get_statistiques_actions(self, dossier_id):
        """Retourne les statistiques des actions d'un dossier"""
        domain = [('dossier_id', '=', dossier_id)]
        
        total = self.search_count(domain)
        
        # Compter par type d'action
        types_count = {}
        for action_type, label in self._fields['type_action'].selection:
            count = self.search_count(domain + [('type_action', '=', action_type)])
            if count > 0:
                types_count[label] = count
        
        # Utilisateurs les plus actifs
        actions = self.search(domain)
        users_count = {}
        for action in actions:
            user_name = action.user_id.name
            users_count[user_name] = users_count.get(user_name, 0) + 1
        
        return {
            'total': total,
            'types_count': types_count,
            'users_count': users_count,
        }

    def name_get(self):
        """Affichage personnalisé du nom"""
        result = []
        for action in self:
            name = f"[{action.type_action_display}] {action.description[:50]}"
            if len(action.description) > 50:
                name += "..."
            result.append((action.id, name))
        return result