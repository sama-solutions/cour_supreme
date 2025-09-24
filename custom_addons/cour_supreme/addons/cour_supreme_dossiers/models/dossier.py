# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError
from datetime import datetime, timedelta
import logging

_logger = logging.getLogger(__name__)


class DossierJudiciaire(models.Model):
    _name = 'cour.supreme.dossier'
    _description = 'Dossier Judiciaire'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'cour.supreme.encryption.mixin']
    _order = 'date_creation desc, numero desc'
    _rec_name = 'numero'

    # Informations de base
    numero = fields.Char(
        string='Numéro de dossier',
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: _('Nouveau'),
        help="Numéro unique du dossier généré automatiquement"
    )
    
    numero_rg = fields.Char(
        string='Numéro RG',
        help="Numéro du registre général"
    )
    
    numero_precedent = fields.Char(
        string='Numéro précédent',
        help="Numéro du dossier en instance précédente"
    )
    
    objet = fields.Char(
        string='Objet du dossier',
        required=True,
        tracking=True,
        help="Description de l'objet du litige"
    )
    
    resume = fields.Text(
        string='Résumé',
        help="Résumé factuel et juridique du dossier"
    )
    
    # Classification
    chambre = fields.Selection([
        ('civile', 'Chambre Civile'),
        ('penale', 'Chambre Pénale'),
        ('administrative', 'Chambre Administrative'),
        ('constitutionnelle', 'Chambre Constitutionnelle'),
        ('electorale', 'Chambre Électorale'),
    ], string='Chambre', required=True, tracking=True)
    
    type_dossier = fields.Selection([
        ('pourvoi_civil', 'Pourvoi en cassation civil'),
        ('pourvoi_penal', 'Pourvoi en cassation pénal'),
        ('pourvoi_administratif', 'Recours en cassation administrative'),
        ('recours_constitutionnel', 'Recours constitutionnel'),
        ('contentieux_electoral', 'Contentieux électoral'),
        ('conflit_competence', 'Conflit de compétence'),
        ('demande_avis', 'Demande d\'avis'),
        ('procedure_urgence', 'Procédure d\'urgence'),
        ('autre', 'Autre'),
    ], string='Type de dossier', required=True, tracking=True)
    
    sous_type = fields.Char(
        string='Sous-type',
        help="Précision sur le type de dossier"
    )
    
    # Statut et workflow
    statut = fields.Selection([
        ('nouveau', 'Nouveau'),
        ('enregistre', 'Enregistré'),
        ('en_verification', 'En vérification'),
        ('recevable', 'Recevable'),
        ('irrecevable', 'Irrecevable'),
        ('assigne', 'Assigné'),
        ('en_instruction', 'En instruction'),
        ('pret_delibere', 'Prêt pour délibéré'),
        ('en_delibere', 'En délibéré'),
        ('juge', 'Jugé'),
        ('notifie', 'Notifié'),
        ('archive', 'Archivé'),
        ('suspendu', 'Suspendu'),
        ('radie', 'Radié'),
    ], string='Statut', default='nouveau', required=True, tracking=True)
    
    priorite = fields.Selection([
        ('normale', 'Normale'),
        ('urgente', 'Urgente'),
        ('tres_urgente', 'Très urgente'),
    ], string='Priorité', default='normale', tracking=True)
    
    # Dates importantes
    date_creation = fields.Datetime(
        string='Date de création',
        default=fields.Datetime.now,
        required=True,
        tracking=True
    )
    
    date_enregistrement = fields.Date(
        string='Date d\'enregistrement',
        tracking=True
    )
    
    date_assignation = fields.Date(
        string='Date d\'assignation',
        tracking=True
    )
    
    date_echeance = fields.Date(
        string='Date d\'échéance',
        compute='_compute_date_echeance',
        store=True,
        help="Date limite de traitement selon les délais légaux"
    )
    
    date_audience = fields.Datetime(
        string='Date d\'audience',
        tracking=True
    )
    
    date_delibere = fields.Date(
        string='Date de mise en délibéré',
        tracking=True
    )
    
    date_decision = fields.Date(
        string='Date de décision',
        tracking=True
    )
    
    date_notification = fields.Date(
        string='Date de notification',
        tracking=True
    )
    
    # Assignation
    formation_id = fields.Many2one(
        'cour.supreme.formation',
        string='Formation de jugement',
        domain="[('chambre', '=', chambre), ('active', '=', True)]",
        tracking=True
    )
    
    magistrat_rapporteur_id = fields.Many2one(
        'res.users',
        string='Magistrat rapporteur',
        domain="[('grade', 'in', ['conseiller', 'president_chambre'])]",
        tracking=True
    )
    
    greffier_id = fields.Many2one(
        'res.users',
        string='Greffier',
        domain="[('grade', 'in', ['greffier', 'greffier_chef'])]",
        tracking=True
    )
    
    # Relations
    partie_ids = fields.One2many(
        'cour.supreme.dossier.partie',
        'dossier_id',
        string='Parties'
    )
    
    piece_ids = fields.One2many(
        'cour.supreme.dossier.piece',
        'dossier_id',
        string='Pièces du dossier'
    )
    
    action_ids = fields.One2many(
        'cour.supreme.dossier.action',
        'dossier_id',
        string='Actions et événements'
    )
    
    # Informations complémentaires
    juridiction_origine = fields.Char(
        string='Juridiction d\'origine',
        help="Juridiction qui a rendu la décision attaquée"
    )
    
    numero_decision_origine = fields.Char(
        string='Numéro décision d\'origine',
        help="Numéro de la décision attaquée"
    )
    
    date_decision_origine = fields.Date(
        string='Date décision d\'origine',
        help="Date de la décision attaquée"
    )
    
    avocat_demandeur = fields.Char(
        string='Avocat du demandeur'
    )
    
    avocat_defendeur = fields.Char(
        string='Avocat du défendeur'
    )
    
    # Champs calculés
    nb_parties = fields.Integer(
        string='Nombre de parties',
        compute='_compute_nb_parties',
        store=True
    )
    
    nb_pieces = fields.Integer(
        string='Nombre de pièces',
        compute='_compute_nb_pieces',
        store=True
    )
    
    nb_actions = fields.Integer(
        string='Nombre d\'actions',
        compute='_compute_nb_actions',
        store=True
    )
    
    delai_ecoule = fields.Integer(
        string='Délai écoulé (jours)',
        compute='_compute_delai_ecoule',
        help="Nombre de jours depuis l'enregistrement"
    )
    
    delai_restant = fields.Integer(
        string='Délai restant (jours)',
        compute='_compute_delai_restant',
        help="Nombre de jours avant échéance"
    )
    
    en_retard = fields.Boolean(
        string='En retard',
        compute='_compute_en_retard',
        help="Indique si le dossier dépasse les délais légaux"
    )
    
    # Métadonnées
    user_id = fields.Many2one(
        'res.users',
        string='Créé par',
        default=lambda self: self.env.user,
        readonly=True
    )
    
    company_id = fields.Many2one(
        'res.company',
        string='Société',
        default=lambda self: self.env.company
    )
    
    active = fields.Boolean(
        string='Actif',
        default=True
    )
    
    # Contraintes SQL
    _sql_constraints = [
        ('numero_unique', 'UNIQUE(numero)', 'Le numéro de dossier doit être unique'),
        ('date_coherence', 'CHECK(date_echeance >= date_enregistrement)', 
         'La date d\'échéance doit être postérieure à la date d\'enregistrement'),
    ]

    @api.depends('partie_ids')
    def _compute_nb_parties(self):
        """Calcule le nombre de parties"""
        for dossier in self:
            dossier.nb_parties = len(dossier.partie_ids)

    @api.depends('piece_ids')
    def _compute_nb_pieces(self):
        """Calcule le nombre de pièces"""
        for dossier in self:
            dossier.nb_pieces = len(dossier.piece_ids)

    @api.depends('action_ids')
    def _compute_nb_actions(self):
        """Calcule le nombre d'actions"""
        for dossier in self:
            dossier.nb_actions = len(dossier.action_ids)

    @api.depends('date_enregistrement', 'type_dossier')
    def _compute_date_echeance(self):
        """Calcule la date d'échéance selon les délais légaux"""
        for dossier in self:
            if dossier.date_enregistrement and dossier.type_dossier:
                Config = self.env['cour.supreme.config']
                delai_key = f'cour_supreme.delai.{dossier.type_dossier}'
                delai_jours = Config.get_param(delai_key, 90)  # 90 jours par défaut
                
                dossier.date_echeance = dossier.date_enregistrement + timedelta(days=delai_jours)
            else:
                dossier.date_echeance = False

    @api.depends('date_enregistrement')
    def _compute_delai_ecoule(self):
        """Calcule le délai écoulé depuis l'enregistrement"""
        for dossier in self:
            if dossier.date_enregistrement:
                delta = fields.Date.today() - dossier.date_enregistrement
                dossier.delai_ecoule = delta.days
            else:
                dossier.delai_ecoule = 0

    @api.depends('date_echeance')
    def _compute_delai_restant(self):
        """Calcule le délai restant avant échéance"""
        for dossier in self:
            if dossier.date_echeance:
                delta = dossier.date_echeance - fields.Date.today()
                dossier.delai_restant = delta.days
            else:
                dossier.delai_restant = 0

    @api.depends('delai_restant')
    def _compute_en_retard(self):
        """Détermine si le dossier est en retard"""
        for dossier in self:
            dossier.en_retard = dossier.delai_restant < 0

    @api.model
    def create(self, vals):
        """Override pour générer le numéro automatiquement"""
        if vals.get('numero', _('Nouveau')) == _('Nouveau'):
            vals['numero'] = self._generate_numero(vals.get('chambre'))
        
        # Enregistrer l'action de création
        dossier = super().create(vals)
        dossier._create_action('creation', 'Création du dossier')
        
        # Log d'audit
        self.env['cour.supreme.audit.log'].log_judicial_action(
            f"Création du dossier {dossier.numero}",
            'cour.supreme.dossier',
            dossier.id,
            dossier.numero,
            f"Dossier créé en chambre {dossier.chambre}"
        )
        
        return dossier

    def write(self, vals):
        """Override pour tracer les modifications"""
        # Capturer les anciennes valeurs pour l'audit
        old_values = {}
        tracked_fields = ['statut', 'formation_id', 'magistrat_rapporteur_id', 'priorite']
        
        for field in tracked_fields:
            if field in vals:
                for record in self:
                    old_values[record.id] = {field: getattr(record, field)}
        
        result = super().write(vals)
        
        # Créer des actions pour les changements importants
        for record in self:
            if 'statut' in vals:
                record._create_action('changement_statut', 
                                    f"Changement de statut vers {vals['statut']}")
            
            if 'formation_id' in vals:
                formation = self.env['cour.supreme.formation'].browse(vals['formation_id'])
                record._create_action('assignation', 
                                    f"Assignation à la formation {formation.name}")
        
        return result

    def _generate_numero(self, chambre):
        """Génère un numéro de dossier selon la chambre"""
        sequence_codes = {
            'civile': 'cour.supreme.dossier.civil',
            'penale': 'cour.supreme.dossier.penal',
            'administrative': 'cour.supreme.dossier.administratif',
            'constitutionnelle': 'cour.supreme.dossier.constitutionnel',
            'electorale': 'cour.supreme.dossier.electoral',
        }
        
        sequence_code = sequence_codes.get(chambre, 'cour.supreme.dossier.civil')
        return self.env['ir.sequence'].next_by_code(sequence_code) or _('Nouveau')

    def _create_action(self, type_action, description, user_id=None):
        """Crée une action dans l'historique du dossier"""
        self.env['cour.supreme.dossier.action'].create({
            'dossier_id': self.id,
            'type_action': type_action,
            'description': description,
            'user_id': user_id or self.env.user.id,
            'date_action': fields.Datetime.now(),
        })

    def action_enregistrer(self):
        """Action d'enregistrement du dossier"""
        for dossier in self:
            if dossier.statut != 'nouveau':
                raise UserError(_("Seuls les nouveaux dossiers peuvent être enregistrés"))
            
            dossier.write({
                'statut': 'enregistre',
                'date_enregistrement': fields.Date.today(),
            })
            
            dossier._create_action('enregistrement', 'Enregistrement du dossier')

    def action_verifier_recevabilite(self):
        """Action de vérification de recevabilité"""
        for dossier in self:
            if dossier.statut != 'enregistre':
                raise UserError(_("Le dossier doit être enregistré pour vérifier la recevabilité"))
            
            dossier.write({'statut': 'en_verification'})
            dossier._create_action('verification', 'Début de vérification de recevabilité')

    def action_declarer_recevable(self):
        """Action de déclaration de recevabilité"""
        for dossier in self:
            if dossier.statut != 'en_verification':
                raise UserError(_("Le dossier doit être en vérification"))
            
            dossier.write({'statut': 'recevable'})
            dossier._create_action('recevabilite', 'Dossier déclaré recevable')

    def action_declarer_irrecevable(self):
        """Action de déclaration d'irrecevabilité"""
        for dossier in self:
            if dossier.statut != 'en_verification':
                raise UserError(_("Le dossier doit être en vérification"))
            
            dossier.write({'statut': 'irrecevable'})
            dossier._create_action('irrecevabilite', 'Dossier déclaré irrecevable')

    def action_assigner_formation(self):
        """Ouvre l'assistant d'assignation à une formation"""
        return {
            'type': 'ir.actions.act_window',
            'name': _('Assigner à une formation'),
            'res_model': 'cour.supreme.dossier.assignment.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_dossier_ids': [(6, 0, self.ids)]},
        }

    def action_commencer_instruction(self):
        """Action de début d'instruction"""
        for dossier in self:
            if dossier.statut not in ['recevable', 'assigne']:
                raise UserError(_("Le dossier doit être recevable et assigné"))
            
            dossier.write({'statut': 'en_instruction'})
            dossier._create_action('instruction', 'Début d\'instruction')

    def action_mettre_en_delibere(self):
        """Action de mise en délibéré"""
        for dossier in self:
            if dossier.statut != 'en_instruction':
                raise UserError(_("Le dossier doit être en instruction"))
            
            dossier.write({
                'statut': 'en_delibere',
                'date_delibere': fields.Date.today(),
            })
            dossier._create_action('delibere', 'Mise en délibéré')

    def action_rendre_decision(self):
        """Action de rendu de décision"""
        for dossier in self:
            if dossier.statut != 'en_delibere':
                raise UserError(_("Le dossier doit être en délibéré"))
            
            dossier.write({
                'statut': 'juge',
                'date_decision': fields.Date.today(),
            })
            dossier._create_action('decision', 'Décision rendue')

    def action_notifier(self):
        """Action de notification aux parties"""
        for dossier in self:
            if dossier.statut != 'juge':
                raise UserError(_("Le dossier doit être jugé"))
            
            dossier.write({
                'statut': 'notifie',
                'date_notification': fields.Date.today(),
            })
            dossier._create_action('notification', 'Notification aux parties')

    def action_archiver(self):
        """Action d'archivage du dossier"""
        for dossier in self:
            if dossier.statut != 'notifie':
                raise UserError(_("Le dossier doit être notifié"))
            
            dossier.write({'statut': 'archive'})
            dossier._create_action('archivage', 'Archivage du dossier')

    @api.model
    def get_dossiers_en_retard(self):
        """Retourne les dossiers en retard"""
        return self.search([('en_retard', '=', True), ('statut', 'not in', ['juge', 'notifie', 'archive'])])

    @api.model
    def get_statistiques_chambre(self, chambre):
        """Retourne les statistiques d'une chambre"""
        domain = [('chambre', '=', chambre)]
        
        total = self.search_count(domain)
        en_cours = self.search_count(domain + [('statut', 'not in', ['archive', 'radie'])])
        en_retard = self.search_count(domain + [('en_retard', '=', True)])
        
        return {
            'total': total,
            'en_cours': en_cours,
            'en_retard': en_retard,
            'taux_retard': (en_retard / en_cours * 100) if en_cours > 0 else 0,
        }

    def name_get(self):
        """Affichage personnalisé du nom"""
        result = []
        for dossier in self:
            name = f"{dossier.numero}"
            if dossier.objet:
                name += f" - {dossier.objet[:50]}{'...' if len(dossier.objet) > 50 else ''}"
            result.append((dossier.id, name))
        return result

    @api.model
    def _name_search(self, name='', args=None, operator='ilike', limit=100, name_get_uid=None):
        """Recherche personnalisée par numéro et objet"""
        args = args or []
        if name:
            args = ['|', ('numero', operator, name), ('objet', operator, name)] + args
        return self._search(args, limit=limit, access_rights_uid=name_get_uid)