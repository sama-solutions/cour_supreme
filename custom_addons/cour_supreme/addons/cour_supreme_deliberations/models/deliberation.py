# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError, AccessError
from datetime import datetime, timedelta
import json
import logging

_logger = logging.getLogger(__name__)


class Deliberation(models.Model):
    _name = 'cour.supreme.deliberation'
    _description = 'Délibération de la Cour Suprême'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'cour.supreme.encryption.mixin']
    _order = 'date_deliberation desc, numero desc'
    _rec_name = 'numero'

    # Informations de base
    numero = fields.Char(
        string='Numéro de délibération',
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: _('Nouveau'),
        help="Numéro unique de la délibération"
    )
    
    objet = fields.Char(
        string='Objet de la délibération',
        required=True,
        tracking=True,
        help="Objet principal de la délibération"
    )
    
    # Relation avec le dossier
    dossier_id = fields.Many2one(
        'cour.supreme.dossier',
        string='Dossier',
        required=True,
        domain="[('statut', 'in', ['en_delibere', 'pret_delibere'])]",
        tracking=True
    )
    
    # Type et formation
    type_deliberation = fields.Selection([
        ('formation_restreinte', 'Formation restreinte (3 magistrats)'),
        ('formation_elargie', 'Formation élargie (5 magistrats)'),
        ('formation_pleniere', 'Formation plénière'),
        ('formation_constitutionnelle', 'Formation constitutionnelle'),
        ('formation_electorale', 'Formation électorale'),
        ('urgence', 'Délibération d\'urgence'),
    ], string='Type de délibération', required=True, tracking=True)
    
    formation_id = fields.Many2one(
        'cour.supreme.formation',
        string='Formation de jugement',
        required=True,
        tracking=True
    )
    
    # Dates importantes
    date_deliberation = fields.Datetime(
        string='Date de délibération',
        required=True,
        tracking=True,
        help="Date et heure de la délibération"
    )
    
    date_convocation = fields.Datetime(
        string='Date de convocation',
        compute='_compute_date_convocation',
        store=True,
        help="Date d'envoi des convocations"
    )
    
    duree_prevue = fields.Float(
        string='Durée prévue (heures)',
        default=2.0,
        help="Durée prévue de la délibération"
    )
    
    duree_reelle = fields.Float(
        string='Durée réelle (heures)',
        help="Durée réelle de la délibération"
    )
    
    # Participants
    president_id = fields.Many2one(
        'res.users',
        string='Président de séance',
        required=True,
        domain="[('grade', 'in', ['premier_president', 'president_chambre'])]",
        tracking=True
    )
    
    magistrat_ids = fields.Many2many(
        'res.users',
        'deliberation_magistrat_rel',
        'deliberation_id',
        'magistrat_id',
        string='Magistrats participants',
        domain="[('grade', 'in', ['conseiller', 'president_chambre', 'premier_president'])]"
    )
    
    rapporteur_id = fields.Many2one(
        'res.users',
        string='Magistrat rapporteur',
        required=True,
        domain="[('grade', 'in', ['conseiller', 'president_chambre'])]",
        tracking=True
    )
    
    greffier_id = fields.Many2one(
        'res.users',
        string='Greffier',
        required=True,
        domain="[('grade', 'in', ['greffier', 'greffier_chef'])]",
        tracking=True
    )
    
    # Statut et workflow
    statut = fields.Selection([
        ('programmee', 'Programmée'),
        ('convoquee', 'Convoquée'),
        ('en_cours', 'En cours'),
        ('suspendue', 'Suspendue'),
        ('terminee', 'Terminée'),
        ('reportee', 'Reportée'),
        ('annulee', 'Annulée'),
    ], string='Statut', default='programmee', required=True, tracking=True)
    
    # Questions de droit
    questions_droit = fields.Text(
        string='Questions de droit',
        required=True,
        help="Questions de droit à trancher"
    )
    
    questions_droit_encrypted = fields.Text(
        string='Questions de droit (chiffrées)',
        help="Version chiffrée des questions de droit"
    )
    
    # Résumé des débats (chiffré)
    resume_debats = fields.Text(
        string='Résumé des débats',
        help="Résumé des débats (confidentiel)"
    )
    
    resume_debats_encrypted = fields.Text(
        string='Résumé des débats (chiffré)',
        help="Version chiffrée du résumé des débats"
    )
    
    # Décision
    decision_majoritaire = fields.Text(
        string='Décision majoritaire',
        help="Décision prise à la majorité"
    )
    
    decision_majoritaire_encrypted = fields.Text(
        string='Décision majoritaire (chiffrée)',
        help="Version chiffrée de la décision majoritaire"
    )
    
    # Votes et quorum
    nb_magistrats_requis = fields.Integer(
        string='Nombre de magistrats requis',
        compute='_compute_nb_magistrats_requis',
        store=True
    )
    
    nb_magistrats_presents = fields.Integer(
        string='Nombre de magistrats présents',
        compute='_compute_nb_magistrats_presents',
        store=True
    )
    
    quorum_atteint = fields.Boolean(
        string='Quorum atteint',
        compute='_compute_quorum_atteint',
        store=True
    )
    
    # Relations
    vote_ids = fields.One2many(
        'cour.supreme.deliberation.vote',
        'deliberation_id',
        string='Votes'
    )
    
    opinion_ids = fields.One2many(
        'cour.supreme.deliberation.opinion',
        'deliberation_id',
        string='Opinions'
    )
    
    seance_ids = fields.One2many(
        'cour.supreme.deliberation.seance',
        'deliberation_id',
        string='Séances'
    )
    
    # Sécurité et confidentialité
    niveau_confidentialite = fields.Selection([
        ('confidentiel', 'Confidentiel'),
        ('secret', 'Secret'),
        ('tres_secret', 'Très secret'),
    ], string='Niveau de confidentialité', default='secret', required=True)
    
    acces_restreint = fields.Boolean(
        string='Accès restreint',
        default=True,
        help="Accès limité aux seuls participants"
    )
    
    # Métadonnées
    user_id = fields.Many2one(
        'res.users',
        string='Créé par',
        default=lambda self: self.env.user,
        readonly=True
    )
    
    date_creation = fields.Datetime(
        string='Date de création',
        default=fields.Datetime.now,
        readonly=True
    )
    
    active = fields.Boolean(
        string='Actif',
        default=True
    )
    
    # Champs calculés
    delai_convocation = fields.Integer(
        string='Délai de convocation (heures)',
        compute='_compute_delai_convocation',
        help="Délai entre convocation et délibération"
    )
    
    nb_votes = fields.Integer(
        string='Nombre de votes',
        compute='_compute_nb_votes'
    )
    
    nb_opinions = fields.Integer(
        string='Nombre d\'opinions',
        compute='_compute_nb_opinions'
    )
    
    # Contraintes SQL
    _sql_constraints = [
        ('numero_unique', 'UNIQUE(numero)', 'Le numéro de délibération doit être unique'),
        ('date_coherence', 'CHECK(date_deliberation > date_creation)', 
         'La date de délibération doit être postérieure à la création'),
    ]

    @api.depends('date_deliberation')
    def _compute_date_convocation(self):
        """Calcule la date de convocation selon les règles"""
        for deliberation in self:
            if deliberation.date_deliberation:
                Config = self.env['cour.supreme.config']
                delai_convocation = Config.get_param('cour_supreme.deliberation.delai_notification.convocation_initiale', 72)
                deliberation.date_convocation = deliberation.date_deliberation - timedelta(hours=delai_convocation)
            else:
                deliberation.date_convocation = False

    @api.depends('type_deliberation')
    def _compute_nb_magistrats_requis(self):
        """Calcule le nombre de magistrats requis selon le type"""
        for deliberation in self:
            Config = self.env['cour.supreme.config']
            param_key = f'cour_supreme.vote.{deliberation.type_deliberation}.nb_magistrats_requis'
            deliberation.nb_magistrats_requis = Config.get_param(param_key, 3)

    @api.depends('magistrat_ids')
    def _compute_nb_magistrats_presents(self):
        """Calcule le nombre de magistrats présents"""
        for deliberation in self:
            deliberation.nb_magistrats_presents = len(deliberation.magistrat_ids)

    @api.depends('nb_magistrats_presents', 'nb_magistrats_requis')
    def _compute_quorum_atteint(self):
        """Détermine si le quorum est atteint"""
        for deliberation in self:
            Config = self.env['cour.supreme.config']
            param_key = f'cour_supreme.vote.{deliberation.type_deliberation}.quorum_minimum'
            quorum_minimum = Config.get_param(param_key, deliberation.nb_magistrats_requis)
            deliberation.quorum_atteint = deliberation.nb_magistrats_presents >= quorum_minimum

    @api.depends('date_convocation', 'date_deliberation')
    def _compute_delai_convocation(self):
        """Calcule le délai de convocation"""
        for deliberation in self:
            if deliberation.date_convocation and deliberation.date_deliberation:
                delta = deliberation.date_deliberation - deliberation.date_convocation
                deliberation.delai_convocation = int(delta.total_seconds() / 3600)
            else:
                deliberation.delai_convocation = 0

    @api.depends('vote_ids')
    def _compute_nb_votes(self):
        """Calcule le nombre de votes"""
        for deliberation in self:
            deliberation.nb_votes = len(deliberation.vote_ids)

    @api.depends('opinion_ids')
    def _compute_nb_opinions(self):
        """Calcule le nombre d'opinions"""
        for deliberation in self:
            deliberation.nb_opinions = len(deliberation.opinion_ids)

    @api.model
    def create(self, vals):
        """Override pour générer le numéro et chiffrer les données sensibles"""
        if vals.get('numero', _('Nouveau')) == _('Nouveau'):
            vals['numero'] = self._generate_numero()
        
        # Chiffrer les données sensibles
        if 'questions_droit' in vals:
            vals['questions_droit_encrypted'] = self.encrypt_field(vals['questions_droit'])
        
        deliberation = super().create(vals)
        
        # Créer une action dans le dossier
        if deliberation.dossier_id:
            deliberation.dossier_id._create_action(
                'delibere',
                f"Délibération programmée: {deliberation.numero}"
            )
        
        # Log d'audit
        self.env['cour.supreme.audit.log'].log_judicial_action(
            f"Création de la délibération {deliberation.numero}",
            'cour.supreme.deliberation',
            deliberation.id,
            deliberation.numero,
            f"Délibération créée pour le dossier {deliberation.dossier_id.numero}"
        )
        
        return deliberation

    def write(self, vals):
        """Override pour chiffrer les données sensibles"""
        # Chiffrer les champs sensibles
        sensitive_fields = ['questions_droit', 'resume_debats', 'decision_majoritaire']
        for field in sensitive_fields:
            if field in vals:
                vals[f'{field}_encrypted'] = self.encrypt_field(vals[field])
        
        result = super().write(vals)
        
        # Créer des actions pour les changements importants
        for record in self:
            if 'statut' in vals:
                record.dossier_id._create_action(
                    'changement_statut_deliberation',
                    f"Délibération {record.numero}: statut changé vers {vals['statut']}"
                )
        
        return result

    def _generate_numero(self):
        """Génère un numéro de délibération"""
        sequence_code = 'cour.supreme.deliberation'
        return self.env['ir.sequence'].next_by_code(sequence_code) or _('Nouveau')

    @api.constrains('magistrat_ids', 'president_id', 'rapporteur_id')
    def _check_participants(self):
        """Valide la cohérence des participants"""
        for deliberation in self:
            # Le président doit être dans la liste des magistrats
            if deliberation.president_id and deliberation.president_id not in deliberation.magistrat_ids:
                raise ValidationError(_("Le président doit être inclus dans la liste des magistrats"))
            
            # Le rapporteur doit être dans la liste des magistrats
            if deliberation.rapporteur_id and deliberation.rapporteur_id not in deliberation.magistrat_ids:
                raise ValidationError(_("Le rapporteur doit être inclus dans la liste des magistrats"))

    @api.constrains('date_deliberation')
    def _check_date_deliberation(self):
        """Valide la date de délibération"""
        for deliberation in self:
            if deliberation.date_deliberation and deliberation.date_deliberation <= fields.Datetime.now():
                if deliberation.statut == 'programmee':
                    raise ValidationError(_("La date de délibération doit être dans le futur"))

    def action_convoquer(self):
        """Action de convocation des magistrats"""
        for deliberation in self:
            if deliberation.statut != 'programmee':
                raise UserError(_("Seules les délibérations programmées peuvent être convoquées"))
            
            if not deliberation.quorum_atteint:
                raise UserError(_("Le quorum n'est pas atteint pour cette délibération"))
            
            # Envoyer les convocations
            deliberation._send_convocations()
            
            deliberation.write({'statut': 'convoquee'})

    def _send_convocations(self):
        """Envoie les convocations aux magistrats"""
        self.ensure_one()
        
        for magistrat in self.magistrat_ids:
            # Créer une notification de convocation
            self.env['cour.supreme.dossier.notification'].create_automatic_notification(
                dossier_id=self.dossier_id.id,
                type_notification='convocation',
                objet=f"Convocation délibération {self.numero}",
                message=f"Vous êtes convoqué(e) à la délibération du dossier {self.dossier_id.numero} "
                       f"le {self.date_deliberation.strftime('%d/%m/%Y à %H:%M')}.",
                priorite='haute',
                date_echeance=self.date_deliberation,
                destinataire_ids=[(6, 0, [magistrat.id])],
                auto_send=True
            )

    def action_commencer(self):
        """Action de début de délibération"""
        for deliberation in self:
            if deliberation.statut != 'convoquee':
                raise UserError(_("La délibération doit être convoquée"))
            
            if not deliberation.quorum_atteint:
                raise UserError(_("Le quorum n'est pas atteint"))
            
            # Vérifier les permissions
            if self.env.user not in deliberation.magistrat_ids:
                raise AccessError(_("Seuls les magistrats participants peuvent commencer la délibération"))
            
            deliberation.write({'statut': 'en_cours'})
            
            # Créer la première séance
            self.env['cour.supreme.deliberation.seance'].create({
                'deliberation_id': deliberation.id,
                'type_seance': 'ouverture',
                'date_debut': fields.Datetime.now(),
                'president_id': deliberation.president_id.id,
                'greffier_id': deliberation.greffier_id.id,
            })

    def action_suspendre(self):
        """Action de suspension de délibération"""
        for deliberation in self:
            if deliberation.statut != 'en_cours':
                raise UserError(_("Seules les délibérations en cours peuvent être suspendues"))
            
            deliberation.write({'statut': 'suspendue'})

    def action_reprendre(self):
        """Action de reprise de délibération"""
        for deliberation in self:
            if deliberation.statut != 'suspendue':
                raise UserError(_("Seules les délibérations suspendues peuvent être reprises"))
            
            deliberation.write({'statut': 'en_cours'})

    def action_terminer(self):
        """Action de fin de délibération"""
        for deliberation in self:
            if deliberation.statut not in ['en_cours', 'suspendue']:
                raise UserError(_("La délibération doit être en cours ou suspendue"))
            
            # Vérifier qu'il y a eu des votes
            if not deliberation.vote_ids:
                raise UserError(_("Aucun vote n'a été enregistré"))
            
            deliberation.write({'statut': 'terminee'})
            
            # Mettre à jour le statut du dossier
            deliberation.dossier_id.write({'statut': 'juge'})

    def action_reporter(self):
        """Action de report de délibération"""
        return {
            'type': 'ir.actions.act_window',
            'name': _('Reporter la délibération'),
            'res_model': 'cour.supreme.deliberation.report.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_deliberation_ids': [(6, 0, self.ids)]},
        }

    def action_annuler(self):
        """Action d'annulation de délibération"""
        for deliberation in self:
            if deliberation.statut in ['terminee']:
                raise UserError(_("Une délibération terminée ne peut pas être annulée"))
            
            deliberation.write({'statut': 'annulee'})

    def action_ouvrir_vote(self):
        """Action d'ouverture du vote"""
        return {
            'type': 'ir.actions.act_window',
            'name': _('Procéder au vote'),
            'res_model': 'cour.supreme.deliberation.vote.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_deliberation_id': self.id},
        }

    def action_generer_pv(self):
        """Action de génération du procès-verbal"""
        self.ensure_one()
        
        if self.statut != 'terminee':
            raise UserError(_("Le procès-verbal ne peut être généré que pour une délibération terminée"))
        
        # Créer le PV
        pv = self.env['cour.supreme.deliberation.pv'].create({
            'deliberation_id': self.id,
            'date_redaction': fields.Datetime.now(),
            'redacteur_id': self.env.user.id,
        })
        
        return {
            'type': 'ir.actions.act_window',
            'name': _('Procès-verbal de délibération'),
            'res_model': 'cour.supreme.deliberation.pv',
            'res_id': pv.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def _get_decrypted_field(self, field_name):
        """Récupère un champ déchiffré"""
        self.ensure_one()
        encrypted_field = f"{field_name}_encrypted"
        if hasattr(self, encrypted_field) and getattr(self, encrypted_field):
            return self.decrypt_field(getattr(self, encrypted_field))
        return getattr(self, field_name, '')

    @api.model
    def get_deliberations_en_cours(self):
        """Retourne les délibérations en cours"""
        return self.search([('statut', 'in', ['programmee', 'convoquee', 'en_cours', 'suspendue'])])

    @api.model
    def get_statistiques_deliberations(self, date_debut=None, date_fin=None):
        """Retourne les statistiques des délibérations"""
        domain = []
        if date_debut:
            domain.append(('date_deliberation', '>=', date_debut))
        if date_fin:
            domain.append(('date_deliberation', '<=', date_fin))
        
        total = self.search_count(domain)
        terminees = self.search_count(domain + [('statut', '=', 'terminee')])
        en_cours = self.search_count(domain + [('statut', 'in', ['programmee', 'convoquee', 'en_cours'])])
        
        return {
            'total': total,
            'terminees': terminees,
            'en_cours': en_cours,
            'taux_completion': (terminees / total * 100) if total > 0 else 0,
        }

    def name_get(self):
        """Affichage personnalisé du nom"""
        result = []
        for deliberation in self:
            name = f"{deliberation.numero}"
            if deliberation.dossier_id:
                name += f" - {deliberation.dossier_id.numero}"
            result.append((deliberation.id, name))
        return result

    @api.model
    def _name_search(self, name='', args=None, operator='ilike', limit=100, name_get_uid=None):
        """Recherche personnalisée par numéro et dossier"""
        args = args or []
        if name:
            args = ['|', ('numero', operator, name), ('dossier_id.numero', operator, name)] + args
        return self._search(args, limit=limit, access_rights_uid=name_get_uid)