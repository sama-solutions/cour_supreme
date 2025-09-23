# -*- coding: utf-8 -*-

from odoo import models, fields, api
from datetime import datetime

class EtatCivilActe(models.Model):
    _name = 'mairie.etat_civil.acte'
    _description = 'Acte d\'État Civil'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date_acte desc'

    name = fields.Char(
        string='Numéro d\'acte',
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: self.env['ir.sequence'].next_by_code('mairie.etat_civil.acte') or '/'
    )
    
    type_acte = fields.Selection([
        ('naissance', 'Naissance'),
        ('mariage', 'Mariage'),
        ('deces', 'Décès'),
        ('reconnaissance', 'Reconnaissance'),
        ('adoption', 'Adoption'),
    ], string='Type d\'acte', required=True, tracking=True)
    
    date_acte = fields.Date(
        string='Date de l\'acte',
        required=True,
        default=fields.Date.today,
        tracking=True
    )
    
    date_evenement = fields.Date(
        string='Date de l\'événement',
        required=True,
        tracking=True
    )
    
    lieu_evenement = fields.Char(
        string='Lieu de l\'événement',
        required=True,
        tracking=True
    )
    
    # Personne principale concernée
    citoyen_id = fields.Many2one(
        'mairie.citoyen',
        string='Citoyen concerné',
        tracking=True
    )
    
    nom_personne = fields.Char(
        string='Nom',
        required=True,
        tracking=True
    )
    
    prenom_personne = fields.Char(
        string='Prénom(s)',
        required=True,
        tracking=True
    )
    
    sexe = fields.Selection([
        ('M', 'Masculin'),
        ('F', 'Féminin'),
    ], string='Sexe', tracking=True)
    
    # Parents (pour naissances)
    nom_pere = fields.Char(string='Nom du père', tracking=True)
    prenom_pere = fields.Char(string='Prénom du père', tracking=True)
    profession_pere = fields.Char(string='Profession du père')
    
    nom_mere = fields.Char(string='Nom de la mère', tracking=True)
    prenom_mere = fields.Char(string='Prénom de la mère', tracking=True)
    profession_mere = fields.Char(string='Profession de la mère')
    
    # Conjoint (pour mariages)
    nom_conjoint = fields.Char(string='Nom du conjoint', tracking=True)
    prenom_conjoint = fields.Char(string='Prénom du conjoint', tracking=True)
    
    # Informations administratives
    registre_numero = fields.Char(string='Numéro de registre')
    page_numero = fields.Char(string='Numéro de page')
    
    officier_etat_civil = fields.Many2one(
        'res.users',
        string='Officier d\'état civil',
        default=lambda self: self.env.user,
        tracking=True
    )
    
    # Témoins
    temoin1_nom = fields.Char(string='Témoin 1 - Nom')
    temoin1_prenom = fields.Char(string='Témoin 1 - Prénom')
    temoin1_profession = fields.Char(string='Témoin 1 - Profession')
    
    temoin2_nom = fields.Char(string='Témoin 2 - Nom')
    temoin2_prenom = fields.Char(string='Témoin 2 - Prénom')
    temoin2_profession = fields.Char(string='Témoin 2 - Profession')
    
    # État et workflow
    state = fields.Selection([
        ('draft', 'Brouillon'),
        ('confirmed', 'Confirmé'),
        ('registered', 'Enregistré'),
        ('archived', 'Archivé'),
    ], string='État', default='draft', tracking=True)
    
    # Observations
    observations = fields.Text(string='Observations')
    
    # Champs calculés
    nom_complet = fields.Char(
        string='Nom complet',
        compute='_compute_nom_complet',
        store=True
    )
    
    age_evenement = fields.Integer(
        string='Âge lors de l\'événement',
        compute='_compute_age_evenement'
    )

    @api.depends('nom_personne', 'prenom_personne')
    def _compute_nom_complet(self):
        for record in self:
            if record.nom_personne and record.prenom_personne:
                record.nom_complet = f"{record.prenom_personne} {record.nom_personne}"
            else:
                record.nom_complet = record.nom_personne or record.prenom_personne or ''

    @api.depends('date_evenement', 'citoyen_id.date_naissance')
    def _compute_age_evenement(self):
        for record in self:
            if record.date_evenement and record.citoyen_id and record.citoyen_id.date_naissance:
                delta = record.date_evenement - record.citoyen_id.date_naissance
                record.age_evenement = delta.days // 365
            else:
                record.age_evenement = 0

    @api.onchange('citoyen_id')
    def _onchange_citoyen_id(self):
        """Remplir automatiquement les informations du citoyen"""
        if self.citoyen_id:
            self.nom_personne = self.citoyen_id.nom
            self.prenom_personne = self.citoyen_id.prenom
            # Autres champs selon disponibilité

    def action_confirm(self):
        """Confirmer l'acte"""
        self.state = 'confirmed'
        self.message_post(body="Acte confirmé")

    def action_register(self):
        """Enregistrer l'acte"""
        self.state = 'registered'
        self.message_post(body="Acte enregistré officiellement")

    def action_archive(self):
        """Archiver l'acte"""
        self.state = 'archived'
        self.message_post(body="Acte archivé")

    def action_reset_to_draft(self):
        """Remettre en brouillon"""
        self.state = 'draft'
        self.message_post(body="Acte remis en brouillon")

    @api.model
    def create(self, vals):
        """Surcharge pour générer la séquence"""
        if vals.get('name', '/') == '/':
            type_acte = vals.get('type_acte', '')
            if type_acte:
                sequence_code = f'mairie.etat_civil.acte.{type_acte}'
                vals['name'] = self.env['ir.sequence'].next_by_code(sequence_code) or '/'
        return super().create(vals)

    def name_get(self):
        """Affichage personnalisé"""
        result = []
        for record in self:
            name = f"{record.name} - {record.nom_complet} ({record.type_acte})"
            result.append((record.id, name))
        return result