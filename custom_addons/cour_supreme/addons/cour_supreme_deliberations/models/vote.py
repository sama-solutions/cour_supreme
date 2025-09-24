# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError, AccessError
import json
import logging

_logger = logging.getLogger(__name__)


class DeliberationVote(models.Model):
    _name = 'cour.supreme.deliberation.vote'
    _description = 'Vote de délibération'
    _inherit = ['cour.supreme.encryption.mixin']
    _order = 'date_vote desc, sequence'
    _rec_name = 'question'

    # Relation avec la délibération
    deliberation_id = fields.Many2one(
        'cour.supreme.deliberation',
        string='Délibération',
        required=True,
        ondelete='cascade'
    )
    
    sequence = fields.Integer(
        string='Séquence',
        default=10,
        help="Ordre des questions de vote"
    )
    
    # Question de vote
    question = fields.Text(
        string='Question de vote',
        required=True,
        help="Question soumise au vote"
    )
    
    question_encrypted = fields.Text(
        string='Question (chiffrée)',
        help="Version chiffrée de la question"
    )
    
    type_question = fields.Selection([
        ('principale', 'Question principale'),
        ('subsidiaire', 'Question subsidiaire'),
        ('procedurale', 'Question procédurale'),
        ('interpretation', 'Question d\'interprétation'),
        ('competence', 'Question de compétence'),
    ], string='Type de question', required=True, default='principale')
    
    # Métadonnées du vote
    date_vote = fields.Datetime(
        string='Date du vote',
        default=fields.Datetime.now,
        required=True
    )
    
    president_vote_id = fields.Many2one(
        'res.users',
        string='Président du vote',
        required=True,
        domain="[('grade', 'in', ['premier_president', 'president_chambre'])]"
    )
    
    # Statut du vote
    statut = fields.Selection([
        ('ouvert', 'Vote ouvert'),
        ('en_cours', 'Vote en cours'),
        ('clos', 'Vote clos'),
        ('annule', 'Vote annulé'),
    ], string='Statut', default='ouvert', required=True)
    
    # Résultats du vote
    nb_votants = fields.Integer(
        string='Nombre de votants',
        compute='_compute_resultats_vote',
        store=True
    )
    
    nb_pour = fields.Integer(
        string='Votes pour',
        compute='_compute_resultats_vote',
        store=True
    )
    
    nb_contre = fields.Integer(
        string='Votes contre',
        compute='_compute_resultats_vote',
        store=True
    )
    
    nb_abstentions = fields.Integer(
        string='Abstentions',
        compute='_compute_resultats_vote',
        store=True
    )
    
    nb_empechements = fields.Integer(
        string='Empêchements',
        compute='_compute_resultats_vote',
        store=True
    )
    
    # Résultat final
    resultat = fields.Selection([
        ('adopte', 'Adopté'),
        ('rejete', 'Rejeté'),
        ('egalite', 'Égalité'),
        ('non_determine', 'Non déterminé'),
    ], string='Résultat', compute='_compute_resultat_final', store=True)
    
    majorite_requise = fields.Integer(
        string='Majorité requise',
        compute='_compute_majorite_requise',
        store=True
    )
    
    majorite_atteinte = fields.Boolean(
        string='Majorité atteinte',
        compute='_compute_resultat_final',
        store=True
    )
    
    # Voix prépondérante
    voix_preponderante_utilisee = fields.Boolean(
        string='Voix prépondérante utilisée',
        default=False,
        help="Indique si la voix prépondérante du président a été utilisée"
    )
    
    voix_preponderante_sens = fields.Selection([
        ('pour', 'Pour'),
        ('contre', 'Contre'),
    ], string='Sens de la voix prépondérante')
    
    # Relations
    vote_individuel_ids = fields.One2many(
        'cour.supreme.deliberation.vote.individuel',
        'vote_id',
        string='Votes individuels'
    )
    
    # Sécurité
    anonymise = fields.Boolean(
        string='Vote anonymisé',
        default=True,
        help="Les votes individuels sont anonymisés"
    )
    
    # Métadonnées
    user_id = fields.Many2one(
        'res.users',
        string='Créé par',
        default=lambda self: self.env.user,
        readonly=True
    )
    
    active = fields.Boolean(
        string='Actif',
        default=True
    )

    @api.depends('vote_individuel_ids', 'vote_individuel_ids.vote_value')
    def _compute_resultats_vote(self):
        """Calcule les résultats du vote"""
        for vote in self:
            votes_individuels = vote.vote_individuel_ids
            
            vote.nb_votants = len(votes_individuels)
            vote.nb_pour = len(votes_individuels.filtered(lambda v: v.vote_value == 'pour'))
            vote.nb_contre = len(votes_individuels.filtered(lambda v: v.vote_value == 'contre'))
            vote.nb_abstentions = len(votes_individuels.filtered(lambda v: v.vote_value == 'abstention'))
            vote.nb_empechements = len(votes_individuels.filtered(lambda v: v.vote_value == 'empechement'))

    @api.depends('deliberation_id.type_deliberation')
    def _compute_majorite_requise(self):
        """Calcule la majorité requise selon le type de délibération"""
        for vote in self:
            Config = self.env['cour.supreme.config']
            param_key = f'cour_supreme.vote.{vote.deliberation_id.type_deliberation}.majorite_requise'
            vote.majorite_requise = Config.get_param(param_key, 2)

    @api.depends('nb_pour', 'nb_contre', 'majorite_requise', 'voix_preponderante_utilisee')
    def _compute_resultat_final(self):
        """Calcule le résultat final du vote"""
        for vote in self:
            nb_pour_final = vote.nb_pour
            nb_contre_final = vote.nb_contre
            
            # Ajouter la voix prépondérante si utilisée
            if vote.voix_preponderante_utilisee:
                if vote.voix_preponderante_sens == 'pour':
                    nb_pour_final += 1
                elif vote.voix_preponderante_sens == 'contre':
                    nb_contre_final += 1
            
            # Déterminer le résultat
            if nb_pour_final >= vote.majorite_requise:
                vote.resultat = 'adopte'
                vote.majorite_atteinte = True
            elif nb_contre_final >= vote.majorite_requise:
                vote.resultat = 'rejete'
                vote.majorite_atteinte = True
            elif nb_pour_final == nb_contre_final:
                vote.resultat = 'egalite'
                vote.majorite_atteinte = False
            else:
                vote.resultat = 'non_determine'
                vote.majorite_atteinte = False

    @api.model
    def create(self, vals):
        """Override pour chiffrer la question"""
        if 'question' in vals:
            vals['question_encrypted'] = self.encrypt_field(vals['question'])
        
        vote = super().create(vals)
        
        # Log d'audit
        self.env['cour.supreme.audit.log'].log_judicial_action(
            f"Création du vote pour la délibération {vote.deliberation_id.numero}",
            'cour.supreme.deliberation.vote',
            vote.id,
            vote.question[:50] + '...' if len(vote.question) > 50 else vote.question,
            f"Vote créé: {vote.type_question}"
        )
        
        return vote

    def write(self, vals):
        """Override pour chiffrer la question"""
        if 'question' in vals:
            vals['question_encrypted'] = self.encrypt_field(vals['question'])
        
        return super().write(vals)

    @api.constrains('voix_preponderante_utilisee', 'voix_preponderante_sens')
    def _check_voix_preponderante(self):
        """Valide l'utilisation de la voix prépondérante"""
        for vote in self:
            if vote.voix_preponderante_utilisee and not vote.voix_preponderante_sens:
                raise ValidationError(_("Le sens de la voix prépondérante doit être précisé"))

    def action_ouvrir_vote(self):
        """Action d'ouverture du vote"""
        for vote in self:
            if vote.statut != 'ouvert':
                raise UserError(_("Le vote doit être en statut 'ouvert'"))
            
            # Vérifier les permissions
            if self.env.user != vote.president_vote_id:
                raise AccessError(_("Seul le président du vote peut ouvrir le vote"))
            
            vote.write({'statut': 'en_cours'})
            
            # Créer les votes individuels pour tous les magistrats
            vote._create_votes_individuels()

    def _create_votes_individuels(self):
        """Crée les votes individuels pour tous les magistrats"""
        self.ensure_one()
        
        for magistrat in self.deliberation_id.magistrat_ids:
            self.env['cour.supreme.deliberation.vote.individuel'].create({
                'vote_id': self.id,
                'magistrat_id': magistrat.id,
                'vote_value': 'non_vote',
            })

    def action_clore_vote(self):
        """Action de clôture du vote"""
        for vote in self:
            if vote.statut != 'en_cours':
                raise UserError(_("Le vote doit être en cours"))
            
            # Vérifier que tous les magistrats ont voté
            votes_manquants = vote.vote_individuel_ids.filtered(lambda v: v.vote_value == 'non_vote')
            if votes_manquants:
                raise UserError(_("Tous les magistrats doivent avoir voté avant la clôture"))
            
            vote.write({'statut': 'clos'})
            
            # Vérifier si la voix prépondérante est nécessaire
            if vote.resultat == 'egalite':
                vote._check_voix_preponderante_necessaire()

    def _check_voix_preponderante_necessaire(self):
        """Vérifie si la voix prépondérante est nécessaire et autorisée"""
        self.ensure_one()
        
        Config = self.env['cour.supreme.config']
        param_key = f'cour_supreme.vote.{self.deliberation_id.type_deliberation}.president_voix_preponderante'
        voix_preponderante_autorisee = Config.get_param(param_key, True)
        
        if voix_preponderante_autorisee:
            # Proposer l'utilisation de la voix prépondérante
            return {
                'type': 'ir.actions.act_window',
                'name': _('Voix prépondérante'),
                'res_model': 'cour.supreme.deliberation.voix.preponderante.wizard',
                'view_mode': 'form',
                'target': 'new',
                'context': {'default_vote_id': self.id},
            }

    def action_utiliser_voix_preponderante(self, sens):
        """Utilise la voix prépondérante du président"""
        self.ensure_one()
        
        if self.resultat != 'egalite':
            raise UserError(_("La voix prépondérante ne peut être utilisée qu'en cas d'égalité"))
        
        # Vérifier les permissions
        if self.env.user != self.president_vote_id:
            raise AccessError(_("Seul le président peut utiliser la voix prépondérante"))
        
        self.write({
            'voix_preponderante_utilisee': True,
            'voix_preponderante_sens': sens,
        })

    def action_annuler_vote(self):
        """Action d'annulation du vote"""
        for vote in self:
            if vote.statut == 'clos':
                raise UserError(_("Un vote clos ne peut pas être annulé"))
            
            vote.write({'statut': 'annule'})

    def get_resultats_anonymises(self):
        """Retourne les résultats anonymisés"""
        self.ensure_one()
        
        if not self.anonymise:
            return self.vote_individuel_ids.read(['magistrat_id', 'vote_value'])
        
        # Retourner seulement les statistiques
        return {
            'nb_pour': self.nb_pour,
            'nb_contre': self.nb_contre,
            'nb_abstentions': self.nb_abstentions,
            'nb_empechements': self.nb_empechements,
            'resultat': self.resultat,
        }

    def _get_decrypted_question(self):
        """Récupère la question déchiffrée"""
        self.ensure_one()
        if self.question_encrypted:
            return self.decrypt_field(self.question_encrypted)
        return self.question

    @api.model
    def get_statistiques_votes(self, deliberation_id):
        """Retourne les statistiques des votes d'une délibération"""
        votes = self.search([('deliberation_id', '=', deliberation_id)])
        
        total_votes = len(votes)
        votes_adoptes = len(votes.filtered(lambda v: v.resultat == 'adopte'))
        votes_rejetes = len(votes.filtered(lambda v: v.resultat == 'rejete'))
        votes_egalite = len(votes.filtered(lambda v: v.resultat == 'egalite'))
        
        return {
            'total_votes': total_votes,
            'votes_adoptes': votes_adoptes,
            'votes_rejetes': votes_rejetes,
            'votes_egalite': votes_egalite,
            'taux_adoption': (votes_adoptes / total_votes * 100) if total_votes > 0 else 0,
        }


class DeliberationVoteIndividuel(models.Model):
    _name = 'cour.supreme.deliberation.vote.individuel'
    _description = 'Vote individuel de magistrat'
    _inherit = ['cour.supreme.encryption.mixin']
    _order = 'date_vote desc'

    # Relations
    vote_id = fields.Many2one(
        'cour.supreme.deliberation.vote',
        string='Vote',
        required=True,
        ondelete='cascade'
    )
    
    magistrat_id = fields.Many2one(
        'res.users',
        string='Magistrat',
        required=True,
        domain="[('grade', 'in', ['conseiller', 'president_chambre', 'premier_president'])]"
    )
    
    # Vote
    vote_value = fields.Selection([
        ('pour', 'Pour'),
        ('contre', 'Contre'),
        ('abstention', 'Abstention'),
        ('empechement', 'Empêchement'),
        ('non_vote', 'Non voté'),
    ], string='Vote', required=True, default='non_vote')
    
    vote_value_encrypted = fields.Char(
        string='Vote (chiffré)',
        help="Version chiffrée du vote"
    )
    
    # Métadonnées
    date_vote = fields.Datetime(
        string='Date du vote',
        help="Date et heure du vote"
    )
    
    motif_empechement = fields.Text(
        string='Motif d\'empêchement',
        help="Motif en cas d'empêchement"
    )
    
    commentaire = fields.Text(
        string='Commentaire',
        help="Commentaire du magistrat (confidentiel)"
    )
    
    commentaire_encrypted = fields.Text(
        string='Commentaire (chiffré)',
        help="Version chiffrée du commentaire"
    )
    
    # Sécurité
    ip_address = fields.Char(
        string='Adresse IP',
        help="Adresse IP lors du vote"
    )
    
    # Contraintes
    _sql_constraints = [
        ('unique_vote_magistrat', 'UNIQUE(vote_id, magistrat_id)', 
         'Un magistrat ne peut voter qu\'une seule fois par question'),
    ]

    @api.model
    def create(self, vals):
        """Override pour chiffrer le vote et le commentaire"""
        if 'vote_value' in vals and vals['vote_value'] != 'non_vote':
            vals['vote_value_encrypted'] = self.encrypt_field(vals['vote_value'])
            vals['date_vote'] = fields.Datetime.now()
        
        if 'commentaire' in vals:
            vals['commentaire_encrypted'] = self.encrypt_field(vals['commentaire'])
        
        # Capturer l'IP
        request = getattr(self.env, 'request', None)
        if request:
            vals['ip_address'] = request.httprequest.environ.get('REMOTE_ADDR')
        
        return super().create(vals)

    def write(self, vals):
        """Override pour chiffrer le vote et le commentaire"""
        if 'vote_value' in vals and vals['vote_value'] != 'non_vote':
            vals['vote_value_encrypted'] = self.encrypt_field(vals['vote_value'])
            if not self.date_vote:
                vals['date_vote'] = fields.Datetime.now()
        
        if 'commentaire' in vals:
            vals['commentaire_encrypted'] = self.encrypt_field(vals['commentaire'])
        
        return super().write(vals)

    @api.constrains('vote_value', 'motif_empechement')
    def _check_empechement(self):
        """Valide le motif d'empêchement"""
        for vote in self:
            if vote.vote_value == 'empechement' and not vote.motif_empechement:
                raise ValidationError(_("Un motif d'empêchement doit être fourni"))

    def action_voter(self, vote_value, commentaire=None):
        """Action de vote du magistrat"""
        self.ensure_one()
        
        # Vérifier les permissions
        if self.env.user != self.magistrat_id:
            raise AccessError(_("Un magistrat ne peut voter que pour lui-même"))
        
        # Vérifier que le vote est ouvert
        if self.vote_id.statut != 'en_cours':
            raise UserError(_("Le vote n'est pas ouvert"))
        
        # Enregistrer le vote
        vals = {'vote_value': vote_value}
        if commentaire:
            vals['commentaire'] = commentaire
        
        self.write(vals)
        
        # Log d'audit (sans révéler le vote)
        self.env['cour.supreme.audit.log'].log_judicial_action(
            f"Vote enregistré pour la délibération {self.vote_id.deliberation_id.numero}",
            'cour.supreme.deliberation.vote.individuel',
            self.id,
            f"Magistrat: {self.magistrat_id.name}",
            "Vote individuel enregistré"
        )

    def _get_decrypted_vote(self):
        """Récupère le vote déchiffré"""
        self.ensure_one()
        if self.vote_value_encrypted:
            return self.decrypt_field(self.vote_value_encrypted)
        return self.vote_value

    def _get_decrypted_commentaire(self):
        """Récupère le commentaire déchiffré"""
        self.ensure_one()
        if self.commentaire_encrypted:
            return self.decrypt_field(self.commentaire_encrypted)
        return self.commentaire