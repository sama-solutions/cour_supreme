# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError, AccessError
from datetime import datetime, timedelta
import pytz
import logging

_logger = logging.getLogger(__name__)


class Audience(models.Model):
    _name = 'cour.supreme.audience'
    _description = 'Audience de la Cour Suprême'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date_audience desc, heure_debut'
    _rec_name = 'numero'

    # Informations de base
    numero = fields.Char(
        string='Numéro d\'audience',
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: _('Nouveau'),
        help="Numéro unique de l'audience généré automatiquement"
    )
    
    titre = fields.Char(
        string='Titre de l\'audience',
        required=True,
        tracking=True,
        help="Titre descriptif de l'audience"
    )
    
    # Classification
    chambre = fields.Selection([
        ('civile', 'Chambre Civile'),
        ('penale', 'Chambre Pénale'),
        ('administrative', 'Chambre Administrative'),
        ('constitutionnelle', 'Chambre Constitutionnelle'),
        ('electorale', 'Chambre Électorale'),
    ], string='Chambre', required=True, tracking=True)
    
    type_audience = fields.Selection([
        ('plaidoiries', 'Audience de plaidoiries'),
        ('mise_en_etat', 'Audience de mise en état'),
        ('refere', 'Audience de référé'),
        ('delibere_public', 'Audience de délibéré public'),
        ('prononce', 'Audience de prononcé'),
        ('constitutionnelle', 'Audience constitutionnelle'),
        ('electorale', 'Audience électorale'),
        ('solennelle', 'Audience solennelle'),
    ], string='Type d\'audience', required=True, tracking=True)
    
    sous_type = fields.Char(
        string='Sous-type',
        help="Précision sur le type d'audience"
    )
    
    # Dates et horaires
    date_audience = fields.Date(
        string='Date de l\'audience',
        required=True,
        tracking=True
    )
    
    heure_debut = fields.Float(
        string='Heure de début',
        required=True,
        help="Heure de début (format 24h, ex: 14.5 pour 14h30)"
    )
    
    heure_fin = fields.Float(
        string='Heure de fin',
        required=True,
        help="Heure de fin prévue"
    )
    
    duree_prevue = fields.Float(
        string='Durée prévue (heures)',
        compute='_compute_duree_prevue',
        store=True,
        help="Durée prévue en heures"
    )
    
    duree_reelle = fields.Float(
        string='Durée réelle (heures)',
        help="Durée réelle de l'audience"
    )
    
    # Formation et participants
    formation_id = fields.Many2one(
        'cour.supreme.formation',
        string='Formation de jugement',
        required=True,
        domain="[('chambre', '=', chambre), ('active', '=', True)]",
        tracking=True
    )
    
    president_id = fields.Many2one(
        'res.users',
        string='Président d\'audience',
        required=True,
        domain="[('grade', 'in', ['premier_president', 'president_chambre'])]",
        tracking=True
    )
    
    magistrat_ids = fields.Many2many(
        'res.users',
        'audience_magistrat_rel',
        'audience_id',
        'magistrat_id',
        string='Magistrats participants',
        domain="[('grade', 'in', ['conseiller', 'president_chambre', 'premier_president'])]"
    )
    
    greffier_id = fields.Many2one(
        'res.users',
        string='Greffier d\'audience',
        required=True,
        domain="[('grade', 'in', ['greffier', 'greffier_chef'])]",
        tracking=True
    )
    
    # Salle et logistique
    salle_id = fields.Many2one(
        'cour.supreme.salle.audience',
        string='Salle d\'audience',
        required=True,
        tracking=True
    )
    
    equipements_requis = fields.Text(
        string='Équipements requis',
        help="Liste des équipements spéciaux requis"
    )
    
    securite_renforcee = fields.Boolean(
        string='Sécurité renforcée',
        default=False,
        help="Indique si une sécurité renforcée est requise"
    )
    
    # Dossiers et affaires
    dossier_ids = fields.Many2many(
        'cour.supreme.dossier',
        'audience_dossier_rel',
        'audience_id',
        'dossier_id',
        string='Dossiers à l\'audience',
        domain="[('formation_id', '=', formation_id)]"
    )
    
    nb_dossiers = fields.Integer(
        string='Nombre de dossiers',
        compute='_compute_nb_dossiers',
        store=True
    )
    
    # Statut et workflow
    statut = fields.Selection([
        ('programmee', 'Programmée'),
        ('convoquee', 'Convoquée'),
        ('confirmee', 'Confirmée'),
        ('en_cours', 'En cours'),
        ('suspendue', 'Suspendue'),
        ('terminee', 'Terminée'),
        ('reportee', 'Reportée'),
        ('annulee', 'Annulée'),
    ], string='Statut', default='programmee', required=True, tracking=True)
    
    # Convocations
    convocation_ids = fields.One2many(
        'cour.supreme.audience.convocation',
        'audience_id',
        string='Convocations'
    )
    
    convocations_envoyees = fields.Boolean(
        string='Convocations envoyées',
        compute='_compute_convocations_envoyees',
        store=True
    )
    
    date_envoi_convocations = fields.Datetime(
        string='Date d\'envoi des convocations',
        tracking=True
    )
    
    # Présences
    nb_presents = fields.Integer(
        string='Nombre de présents',
        default=0,
        help="Nombre de personnes présentes à l'audience"
    )
    
    nb_absents = fields.Integer(
        string='Nombre d\'absents',
        default=0,
        help="Nombre de personnes absentes"
    )
    
    taux_presence = fields.Float(
        string='Taux de présence (%)',
        compute='_compute_taux_presence',
        help="Pourcentage de présence"
    )
    
    # Procès-verbal
    pv_id = fields.Many2one(
        'cour.supreme.audience.pv',
        string='Procès-verbal',
        help="Procès-verbal de l'audience"
    )
    
    pv_genere = fields.Boolean(
        string='PV généré',
        compute='_compute_pv_genere',
        help="Indique si le PV a été généré"
    )
    
    # Enregistrement
    enregistrement_audio = fields.Boolean(
        string='Enregistrement audio',
        default=False,
        help="Indique si l'audience est enregistrée en audio"
    )
    
    enregistrement_video = fields.Boolean(
        string='Enregistrement vidéo',
        default=False,
        help="Indique si l'audience est enregistrée en vidéo"
    )
    
    # Observations
    observations = fields.Text(
        string='Observations',
        help="Observations particulières sur l'audience"
    )
    
    incidents = fields.Text(
        string='Incidents',
        help="Incidents survenus pendant l'audience"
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
    
    # Champs calculés
    delai_convocation = fields.Integer(
        string='Délai de convocation (jours)',
        compute='_compute_delai_convocation',
        help="Nombre de jours entre création et audience"
    )
    
    en_retard = fields.Boolean(
        string='En retard',
        compute='_compute_en_retard',
        help="Indique si l'audience a commencé en retard"
    )
    
    active = fields.Boolean(
        string='Actif',
        default=True
    )
    
    # Contraintes SQL
    _sql_constraints = [
        ('numero_unique', 'UNIQUE(numero)', 'Le numéro d\'audience doit être unique'),
        ('heure_coherence', 'CHECK(heure_fin > heure_debut)', 
         'L\'heure de fin doit être postérieure à l\'heure de début'),
        ('date_future', 'CHECK(date_audience >= CURRENT_DATE)', 
         'La date d\'audience doit être dans le futur'),
    ]

    @api.depends('heure_debut', 'heure_fin')
    def _compute_duree_prevue(self):
        """Calcule la durée prévue de l'audience"""
        for audience in self:
            if audience.heure_debut and audience.heure_fin:
                audience.duree_prevue = audience.heure_fin - audience.heure_debut
            else:
                audience.duree_prevue = 0

    @api.depends('dossier_ids')
    def _compute_nb_dossiers(self):
        """Calcule le nombre de dossiers"""
        for audience in self:
            audience.nb_dossiers = len(audience.dossier_ids)

    @api.depends('convocation_ids')
    def _compute_convocations_envoyees(self):
        """Détermine si les convocations ont été envoyées"""
        for audience in self:
            audience.convocations_envoyees = any(
                conv.statut == 'envoyee' for conv in audience.convocation_ids
            )

    @api.depends('nb_presents', 'nb_absents')
    def _compute_taux_presence(self):
        """Calcule le taux de présence"""
        for audience in self:
            total = audience.nb_presents + audience.nb_absents
            if total > 0:
                audience.taux_presence = (audience.nb_presents / total) * 100
            else:
                audience.taux_presence = 0

    @api.depends('pv_id')
    def _compute_pv_genere(self):
        """Détermine si le PV a été généré"""
        for audience in self:
            audience.pv_genere = bool(audience.pv_id)

    @api.depends('date_creation', 'date_audience')
    def _compute_delai_convocation(self):
        """Calcule le délai de convocation"""
        for audience in self:
            if audience.date_creation and audience.date_audience:
                delta = audience.date_audience - audience.date_creation.date()
                audience.delai_convocation = delta.days
            else:
                audience.delai_convocation = 0

    @api.depends('heure_debut', 'statut')
    def _compute_en_retard(self):
        """Détermine si l'audience est en retard"""
        for audience in self:
            if audience.statut == 'en_cours' and audience.date_audience == fields.Date.today():
                heure_actuelle = datetime.now().hour + datetime.now().minute / 60.0
                audience.en_retard = heure_actuelle > audience.heure_debut + 0.25  # 15 min de tolérance
            else:
                audience.en_retard = False

    @api.model
    def create(self, vals):
        """Override pour générer le numéro automatiquement"""
        if vals.get('numero', _('Nouveau')) == _('Nouveau'):
            vals['numero'] = self._generate_numero(vals.get('chambre'))
        
        audience = super().create(vals)
        
        # Log d'audit
        self.env['cour.supreme.audit.log'].log_judicial_action(
            f"Création de l'audience {audience.numero}",
            'cour.supreme.audience',
            audience.id,
            audience.numero,
            f"Audience programmée le {audience.date_audience} en {audience.chambre}"
        )
        
        return audience

    def write(self, vals):
        """Override pour tracer les modifications importantes"""
        result = super().write(vals)
        
        # Créer des actions pour les changements importants
        for audience in self:
            if 'statut' in vals:
                audience._log_changement_statut(vals['statut'])
            
            if 'date_audience' in vals or 'heure_debut' in vals:
                audience._log_changement_horaire()
        
        return result

    def _generate_numero(self, chambre):
        """Génère un numéro d'audience selon la chambre"""
        sequence_codes = {
            'civile': 'cour.supreme.audience.civil',
            'penale': 'cour.supreme.audience.penal',
            'administrative': 'cour.supreme.audience.administratif',
            'constitutionnelle': 'cour.supreme.audience.constitutionnel',
            'electorale': 'cour.supreme.audience.electoral',
        }
        
        sequence_code = sequence_codes.get(chambre, 'cour.supreme.audience.civil')
        return self.env['ir.sequence'].next_by_code(sequence_code) or _('Nouveau')

    def _log_changement_statut(self, nouveau_statut):
        """Log le changement de statut"""
        self.env['cour.supreme.audit.log'].log_judicial_action(
            f"Changement statut audience {self.numero}: {nouveau_statut}",
            'cour.supreme.audience',
            self.id,
            self.numero,
            f"Statut changé vers {nouveau_statut}"
        )

    def _log_changement_horaire(self):
        """Log le changement d'horaire"""
        self.env['cour.supreme.audit.log'].log_judicial_action(
            f"Modification horaire audience {self.numero}",
            'cour.supreme.audience',
            self.id,
            self.numero,
            f"Horaire modifié: {self.date_audience} à {self.heure_debut}h"
        )

    @api.constrains('formation_id', 'magistrat_ids', 'president_id')
    def _check_coherence_formation(self):
        """Vérifie la cohérence de la formation"""
        for audience in self:
            if audience.formation_id:
                # Le président doit faire partie de la formation
                if audience.president_id and audience.president_id not in audience.formation_id.magistrat_ids:
                    raise ValidationError(
                        _("Le président d'audience doit faire partie de la formation de jugement")
                    )
                
                # Les magistrats doivent faire partie de la formation
                magistrats_hors_formation = audience.magistrat_ids - audience.formation_id.magistrat_ids
                if magistrats_hors_formation:
                    raise ValidationError(
                        _("Tous les magistrats doivent faire partie de la formation de jugement")
                    )

    @api.constrains('date_audience', 'heure_debut', 'salle_id')
    def _check_disponibilite_salle(self):
        """Vérifie la disponibilité de la salle"""
        for audience in self:
            if audience.salle_id and audience.date_audience and audience.heure_debut:
                # Chercher les conflits de salle
                conflits = self.search([
                    ('id', '!=', audience.id),
                    ('salle_id', '=', audience.salle_id.id),
                    ('date_audience', '=', audience.date_audience),
                    ('statut', 'not in', ['annulee', 'reportee']),
                    '|',
                    '&', ('heure_debut', '<=', audience.heure_debut), ('heure_fin', '>', audience.heure_debut),
                    '&', ('heure_debut', '<', audience.heure_fin), ('heure_fin', '>=', audience.heure_fin),
                ])
                
                if conflits:
                    raise ValidationError(
                        _("La salle %s est déjà occupée à cette date et heure") % audience.salle_id.name
                    )

    def action_envoyer_convocations(self):
        """Action d'envoi des convocations"""
        return {
            'type': 'ir.actions.act_window',
            'name': _('Envoyer les convocations'),
            'res_model': 'cour.supreme.audience.convocation.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_audience_id': self.id},
        }

    def action_confirmer_audience(self):
        """Action de confirmation de l'audience"""
        for audience in self:
            if audience.statut != 'convoquee':
                raise UserError(_("Seules les audiences convoquées peuvent être confirmées"))
            
            # Vérifier que les convocations ont été envoyées
            if not audience.convocations_envoyees:
                raise UserError(_("Les convocations doivent être envoyées avant confirmation"))
            
            audience.write({'statut': 'confirmee'})

    def action_commencer_audience(self):
        """Action de début d'audience"""
        for audience in self:
            if audience.statut not in ['confirmee', 'convoquee']:
                raise UserError(_("L'audience doit être confirmée pour commencer"))
            
            if audience.date_audience != fields.Date.today():
                raise UserError(_("L'audience ne peut commencer que le jour prévu"))
            
            # Vérifier les permissions
            if self.env.user not in audience.magistrat_ids and self.env.user != audience.greffier_id:
                raise AccessError(_("Seuls les participants peuvent commencer l'audience"))
            
            audience.write({'statut': 'en_cours'})
            
            # Créer le PV automatiquement
            audience._creer_pv_automatique()

    def action_suspendre_audience(self):
        """Action de suspension d'audience"""
        for audience in self:
            if audience.statut != 'en_cours':
                raise UserError(_("Seules les audiences en cours peuvent être suspendues"))
            
            audience.write({'statut': 'suspendue'})

    def action_reprendre_audience(self):
        """Action de reprise d'audience"""
        for audience in self:
            if audience.statut != 'suspendue':
                raise UserError(_("Seules les audiences suspendues peuvent être reprises"))
            
            audience.write({'statut': 'en_cours'})

    def action_terminer_audience(self):
        """Action de fin d'audience"""
        for audience in self:
            if audience.statut not in ['en_cours', 'suspendue']:
                raise UserError(_("L'audience doit être en cours ou suspendue"))
            
            # Calculer la durée réelle
            if audience.date_audience == fields.Date.today():
                heure_actuelle = datetime.now().hour + datetime.now().minute / 60.0
                audience.duree_reelle = heure_actuelle - audience.heure_debut
            
            audience.write({'statut': 'terminee'})
            
            # Finaliser le PV
            if audience.pv_id:
                audience.pv_id.action_finaliser()

    def action_reporter_audience(self):
        """Action de report d'audience"""
        return {
            'type': 'ir.actions.act_window',
            'name': _('Reporter l\'audience'),
            'res_model': 'cour.supreme.audience.report.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_audience_id': self.id},
        }

    def action_annuler_audience(self):
        """Action d'annulation d'audience"""
        for audience in self:
            if audience.statut in ['terminee']:
                raise UserError(_("Une audience terminée ne peut pas être annulée"))
            
            audience.write({'statut': 'annulee'})
            
            # Notifier l'annulation
            audience._notifier_annulation()

    def _creer_pv_automatique(self):
        """Crée automatiquement le PV de l'audience"""
        self.ensure_one()
        
        if not self.pv_id:
            pv = self.env['cour.supreme.audience.pv'].create({
                'audience_id': self.id,
                'type_pv': self.type_audience,
                'date_redaction': fields.Datetime.now(),
                'redacteur_id': self.greffier_id.id,
            })
            
            self.pv_id = pv.id

    def _notifier_annulation(self):
        """Notifie l'annulation de l'audience"""
        self.ensure_one()
        
        # Notifier tous les participants
        for convocation in self.convocation_ids:
            if convocation.destinataire_id:
                self.env['mail.activity'].create({
                    'activity_type_id': self.env.ref('mail.mail_activity_data_warning').id,
                    'summary': f"Audience annulée - {self.numero}",
                    'note': f"""
                    L'audience du {self.date_audience.strftime('%d/%m/%Y')} à {self.heure_debut}h 
                    en salle {self.salle_id.name} a été annulée.
                    
                    Vous serez informé(e) de la nouvelle date.
                    """,
                    'res_model': 'cour.supreme.audience',
                    'res_id': self.id,
                    'user_id': convocation.destinataire_id.id,
                })

    def action_generer_planning(self):
        """Action de génération du planning"""
        return {
            'type': 'ir.actions.report',
            'report_name': 'cour_supreme_audiences.report_planning_audience',
            'report_type': 'qweb-pdf',
            'res_ids': self.ids,
            'context': self.env.context,
        }

    def action_optimiser_planning(self):
        """Action d'optimisation du planning"""
        return {
            'type': 'ir.actions.act_window',
            'name': _('Optimiser le planning'),
            'res_model': 'cour.supreme.audience.optimisation.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_audience_ids': [(6, 0, self.ids)]},
        }

    @api.model
    def get_audiences_jour(self, date_jour=None):
        """Retourne les audiences d'un jour donné"""
        if not date_jour:
            date_jour = fields.Date.today()
        
        return self.search([
            ('date_audience', '=', date_jour),
            ('statut', 'not in', ['annulee'])
        ], order='heure_debut')

    @api.model
    def get_audiences_semaine(self, date_debut=None):
        """Retourne les audiences d'une semaine"""
        if not date_debut:
            date_debut = fields.Date.today()
        
        date_fin = date_debut + timedelta(days=6)
        
        return self.search([
            ('date_audience', '>=', date_debut),
            ('date_audience', '<=', date_fin),
            ('statut', 'not in', ['annulee'])
        ], order='date_audience, heure_debut')

    @api.model
    def get_statistiques_audiences(self, date_debut=None, date_fin=None):
        """Retourne les statistiques des audiences"""
        domain = []
        if date_debut:
            domain.append(('date_audience', '>=', date_debut))
        if date_fin:
            domain.append(('date_audience', '<=', date_fin))
        
        total = self.search_count(domain)
        terminees = self.search_count(domain + [('statut', '=', 'terminee')])
        annulees = self.search_count(domain + [('statut', '=', 'annulee')])
        reportees = self.search_count(domain + [('statut', '=', 'reportee')])
        
        return {
            'total': total,
            'terminees': terminees,
            'annulees': annulees,
            'reportees': reportees,
            'taux_realisation': (terminees / total * 100) if total > 0 else 0,
            'taux_annulation': (annulees / total * 100) if total > 0 else 0,
        }

    def name_get(self):
        """Affichage personnalisé du nom"""
        result = []
        for audience in self:
            name = f"{audience.numero}"
            if audience.date_audience:
                name += f" - {audience.date_audience.strftime('%d/%m/%Y')}"
            if audience.type_audience:
                name += f" ({dict(audience._fields['type_audience'].selection)[audience.type_audience]})"
            result.append((audience.id, name))
        return result

    @api.model
    def _name_search(self, name='', args=None, operator='ilike', limit=100, name_get_uid=None):
        """Recherche personnalisée par numéro et titre"""
        args = args or []
        if name:
            args = ['|', ('numero', operator, name), ('titre', operator, name)] + args
        return self._search(args, limit=limit, access_rights_uid=name_get_uid)