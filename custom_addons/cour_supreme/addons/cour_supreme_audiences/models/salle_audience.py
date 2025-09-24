# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError
from datetime import datetime, timedelta
import logging

_logger = logging.getLogger(__name__)


class SalleAudience(models.Model):
    _name = 'cour.supreme.salle.audience'
    _description = 'Salle d\'audience'
    _order = 'sequence, name'

    name = fields.Char(
        string='Nom de la salle',
        required=True,
        help="Nom de la salle d'audience"
    )
    
    code = fields.Char(
        string='Code',
        required=True,
        help="Code unique de la salle"
    )
    
    description = fields.Text(
        string='Description',
        help="Description détaillée de la salle"
    )
    
    sequence = fields.Integer(
        string='Séquence',
        default=10,
        help="Ordre d'affichage"
    )
    
    # Caractéristiques physiques
    capacite = fields.Integer(
        string='Capacité',
        required=True,
        help="Nombre de places assises"
    )
    
    superficie = fields.Float(
        string='Superficie (m²)',
        help="Superficie de la salle en mètres carrés"
    )
    
    etage = fields.Integer(
        string='Étage',
        default=0,
        help="Étage où se trouve la salle (0 = RDC)"
    )
    
    # Accessibilité
    accessible_pmr = fields.Boolean(
        string='Accessible PMR',
        default=True,
        help="Accessible aux personnes à mobilité réduite"
    )
    
    ascenseur_proche = fields.Boolean(
        string='Ascenseur proche',
        default=False,
        help="Ascenseur à proximité"
    )
    
    # Équipements
    equipement_ids = fields.Many2many(
        'cour.supreme.salle.equipement',
        'salle_equipement_rel',
        'salle_id',
        'equipement_id',
        string='Équipements'
    )
    
    sonorisation = fields.Boolean(
        string='Sonorisation',
        default=True,
        help="Système de sonorisation disponible"
    )
    
    video_projection = fields.Boolean(
        string='Vidéo projection',
        default=False,
        help="Système de vidéo projection"
    )
    
    enregistrement_audio = fields.Boolean(
        string='Enregistrement audio',
        default=False,
        help="Système d'enregistrement audio"
    )
    
    enregistrement_video = fields.Boolean(
        string='Enregistrement vidéo',
        default=False,
        help="Système d'enregistrement vidéo"
    )
    
    visioconference = fields.Boolean(
        string='Visioconférence',
        default=False,
        help="Équipement de visioconférence"
    )
    
    climatisation = fields.Boolean(
        string='Climatisation',
        default=True,
        help="Système de climatisation"
    )
    
    wifi = fields.Boolean(
        string='WiFi',
        default=True,
        help="Accès WiFi disponible"
    )
    
    # Sécurité
    securite_renforcee = fields.Boolean(
        string='Sécurité renforcée',
        default=False,
        help="Salle avec sécurité renforcée"
    )
    
    controle_acces = fields.Boolean(
        string='Contrôle d\'accès',
        default=True,
        help="Système de contrôle d'accès"
    )
    
    cameras_surveillance = fields.Boolean(
        string='Caméras de surveillance',
        default=True,
        help="Caméras de surveillance installées"
    )
    
    # Configuration judiciaire
    chambre_ids = fields.Many2many(
        'cour.supreme.formation',
        'salle_chambre_rel',
        'salle_id',
        'formation_id',
        string='Chambres autorisées',
        help="Chambres autorisées à utiliser cette salle"
    )
    
    type_audience_ids = fields.Many2many(
        'cour.supreme.audience.type',
        'salle_type_audience_rel',
        'salle_id',
        'type_id',
        string='Types d\'audience autorisés'
    )
    
    # Disponibilité
    active = fields.Boolean(
        string='Active',
        default=True,
        help="Salle disponible pour réservation"
    )
    
    en_maintenance = fields.Boolean(
        string='En maintenance',
        default=False,
        help="Salle temporairement indisponible"
    )
    
    date_debut_maintenance = fields.Date(
        string='Début maintenance',
        help="Date de début de la maintenance"
    )
    
    date_fin_maintenance = fields.Date(
        string='Fin maintenance',
        help="Date de fin prévue de la maintenance"
    )
    
    # Horaires d'ouverture
    horaire_ouverture = fields.Float(
        string='Heure d\'ouverture',
        default=8.0,
        help="Heure d'ouverture de la salle"
    )
    
    horaire_fermeture = fields.Float(
        string='Heure de fermeture',
        default=18.0,
        help="Heure de fermeture de la salle"
    )
    
    # Statistiques d'utilisation
    nb_audiences_total = fields.Integer(
        string='Nombre d\'audiences total',
        compute='_compute_statistiques_utilisation',
        help="Nombre total d'audiences tenues"
    )
    
    nb_audiences_mois = fields.Integer(
        string='Audiences ce mois',
        compute='_compute_statistiques_utilisation',
        help="Nombre d'audiences ce mois"
    )
    
    taux_occupation = fields.Float(
        string='Taux d\'occupation (%)',
        compute='_compute_taux_occupation',
        help="Taux d'occupation de la salle"
    )
    
    # Réservations
    reservation_ids = fields.One2many(
        'cour.supreme.audience',
        'salle_id',
        string='Réservations'
    )
    
    # Responsable
    responsable_id = fields.Many2one(
        'res.users',
        string='Responsable de salle',
        help="Responsable de la gestion de la salle"
    )
    
    # Contact
    telephone = fields.Char(
        string='Téléphone',
        help="Numéro de téléphone de la salle"
    )
    
    email = fields.Char(
        string='Email',
        help="Adresse email pour réservations"
    )
    
    # Contraintes SQL
    _sql_constraints = [
        ('code_unique', 'UNIQUE(code)', 'Le code de la salle doit être unique'),
        ('capacite_positive', 'CHECK(capacite > 0)', 'La capacité doit être positive'),
        ('horaires_coherents', 'CHECK(horaire_fermeture > horaire_ouverture)', 
         'L\'heure de fermeture doit être postérieure à l\'ouverture'),
    ]

    @api.depends('reservation_ids')
    def _compute_statistiques_utilisation(self):
        """Calcule les statistiques d'utilisation"""
        for salle in self:
            # Total des audiences
            salle.nb_audiences_total = len(salle.reservation_ids.filtered(
                lambda r: r.statut == 'terminee'
            ))
            
            # Audiences ce mois
            debut_mois = fields.Date.today().replace(day=1)
            fin_mois = (debut_mois + timedelta(days=32)).replace(day=1) - timedelta(days=1)
            
            salle.nb_audiences_mois = len(salle.reservation_ids.filtered(
                lambda r: r.statut == 'terminee' and 
                         debut_mois <= r.date_audience <= fin_mois
            ))

    @api.depends('reservation_ids')
    def _compute_taux_occupation(self):
        """Calcule le taux d'occupation de la salle"""
        for salle in self:
            # Calcul sur le mois en cours
            debut_mois = fields.Date.today().replace(day=1)
            fin_mois = (debut_mois + timedelta(days=32)).replace(day=1) - timedelta(days=1)
            
            # Jours ouvrables du mois
            jours_ouvrables = 0
            date_courante = debut_mois
            while date_courante <= fin_mois:
                if date_courante.weekday() < 5:  # Lundi à vendredi
                    jours_ouvrables += 1
                date_courante += timedelta(days=1)
            
            # Heures disponibles par jour
            heures_par_jour = salle.horaire_fermeture - salle.horaire_ouverture
            heures_totales = jours_ouvrables * heures_par_jour
            
            # Heures utilisées
            audiences_mois = salle.reservation_ids.filtered(
                lambda r: debut_mois <= r.date_audience <= fin_mois and 
                         r.statut in ['terminee', 'en_cours']
            )
            
            heures_utilisees = sum(audiences_mois.mapped('duree_prevue'))
            
            if heures_totales > 0:
                salle.taux_occupation = (heures_utilisees / heures_totales) * 100
            else:
                salle.taux_occupation = 0

    @api.constrains('date_debut_maintenance', 'date_fin_maintenance')
    def _check_dates_maintenance(self):
        """Vérifie la cohérence des dates de maintenance"""
        for salle in self:
            if salle.date_debut_maintenance and salle.date_fin_maintenance:
                if salle.date_fin_maintenance <= salle.date_debut_maintenance:
                    raise ValidationError(
                        _("La date de fin de maintenance doit être postérieure au début")
                    )

    def action_programmer_maintenance(self):
        """Action de programmation de maintenance"""
        return {
            'type': 'ir.actions.act_window',
            'name': _('Programmer la maintenance'),
            'res_model': 'cour.supreme.salle.maintenance.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_salle_id': self.id},
        }

    def action_voir_planning(self):
        """Action pour voir le planning de la salle"""
        return {
            'type': 'ir.actions.act_window',
            'name': f'Planning - {self.name}',
            'res_model': 'cour.supreme.audience',
            'view_mode': 'calendar,tree,form',
            'domain': [('salle_id', '=', self.id)],
            'context': {
                'default_salle_id': self.id,
                'search_default_futures': 1,
            },
        }

    def action_reserver_salle(self):
        """Action de réservation de la salle"""
        return {
            'type': 'ir.actions.act_window',
            'name': f'Réserver - {self.name}',
            'res_model': 'cour.supreme.audience',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_salle_id': self.id},
        }

    def check_disponibilite(self, date_audience, heure_debut, heure_fin):
        """Vérifie la disponibilité de la salle"""
        self.ensure_one()
        
        # Vérifier si la salle est active
        if not self.active:
            return False, _("La salle n'est pas active")
        
        # Vérifier la maintenance
        if self.en_maintenance:
            if (self.date_debut_maintenance and 
                self.date_fin_maintenance and
                self.date_debut_maintenance <= date_audience <= self.date_fin_maintenance):
                return False, _("La salle est en maintenance")
        
        # Vérifier les horaires d'ouverture
        if heure_debut < self.horaire_ouverture or heure_fin > self.horaire_fermeture:
            return False, _("Hors des horaires d'ouverture de la salle")
        
        # Vérifier les conflits de réservation
        conflits = self.env['cour.supreme.audience'].search([
            ('salle_id', '=', self.id),
            ('date_audience', '=', date_audience),
            ('statut', 'not in', ['annulee', 'reportee']),
            '|',
            '&', ('heure_debut', '<=', heure_debut), ('heure_fin', '>', heure_debut),
            '&', ('heure_debut', '<', heure_fin), ('heure_fin', '>=', heure_fin),
        ])
        
        if conflits:
            return False, _("La salle est déjà réservée à cette heure")
        
        return True, _("Salle disponible")

    def get_creneaux_libres(self, date_audience, duree_souhaitee=2.0):
        """Retourne les créneaux libres pour une date donnée"""
        self.ensure_one()
        
        # Vérifier la disponibilité de base
        disponible, message = self.check_disponibilite(date_audience, 
                                                      self.horaire_ouverture, 
                                                      self.horaire_fermeture)
        if not disponible and "maintenance" in message:
            return []
        
        # Récupérer les réservations existantes
        reservations = self.env['cour.supreme.audience'].search([
            ('salle_id', '=', self.id),
            ('date_audience', '=', date_audience),
            ('statut', 'not in', ['annulee', 'reportee']),
        ], order='heure_debut')
        
        # Calculer les créneaux libres
        creneaux_libres = []
        heure_courante = self.horaire_ouverture
        
        for reservation in reservations:
            # Créneau avant la réservation
            if reservation.heure_debut - heure_courante >= duree_souhaitee:
                creneaux_libres.append({
                    'debut': heure_courante,
                    'fin': reservation.heure_debut,
                    'duree': reservation.heure_debut - heure_courante,
                })
            
            heure_courante = max(heure_courante, reservation.heure_fin)
        
        # Créneau après la dernière réservation
        if self.horaire_fermeture - heure_courante >= duree_souhaitee:
            creneaux_libres.append({
                'debut': heure_courante,
                'fin': self.horaire_fermeture,
                'duree': self.horaire_fermeture - heure_courante,
            })
        
        return creneaux_libres

    @api.model
    def get_salles_disponibles(self, date_audience, heure_debut, heure_fin, 
                              chambre=None, capacite_min=None):
        """Retourne les salles disponibles selon les critères"""
        domain = [('active', '=', True)]
        
        # Filtrer par chambre si spécifiée
        if chambre:
            domain.append(('chambre_ids.chambre', '=', chambre))
        
        # Filtrer par capacité minimale
        if capacite_min:
            domain.append(('capacite', '>=', capacite_min))
        
        salles = self.search(domain)
        salles_disponibles = []
        
        for salle in salles:
            disponible, message = salle.check_disponibilite(date_audience, heure_debut, heure_fin)
            if disponible:
                salles_disponibles.append(salle)
        
        return salles_disponibles

    def action_generer_rapport_utilisation(self):
        """Génère un rapport d'utilisation de la salle"""
        return {
            'type': 'ir.actions.report',
            'report_name': 'cour_supreme_audiences.report_utilisation_salle',
            'report_type': 'qweb-pdf',
            'res_ids': self.ids,
            'context': self.env.context,
        }

    def name_get(self):
        """Affichage personnalisé du nom"""
        result = []
        for salle in self:
            name = f"{salle.name}"
            if salle.code:
                name += f" ({salle.code})"
            if salle.capacite:
                name += f" - {salle.capacite} places"
            result.append((salle.id, name))
        return result


class SalleEquipement(models.Model):
    _name = 'cour.supreme.salle.equipement'
    _description = 'Équipement de salle d\'audience'
    _order = 'name'

    name = fields.Char(
        string='Nom de l\'équipement',
        required=True
    )
    
    code = fields.Char(
        string='Code',
        required=True
    )
    
    description = fields.Text(
        string='Description'
    )
    
    type_equipement = fields.Selection([
        ('audio', 'Audio'),
        ('video', 'Vidéo'),
        ('informatique', 'Informatique'),
        ('mobilier', 'Mobilier'),
        ('securite', 'Sécurité'),
        ('confort', 'Confort'),
        ('autre', 'Autre'),
    ], string='Type d\'équipement', required=True)
    
    obligatoire = fields.Boolean(
        string='Obligatoire',
        default=False,
        help="Équipement obligatoire pour certains types d'audience"
    )
    
    en_panne = fields.Boolean(
        string='En panne',
        default=False
    )
    
    date_derniere_maintenance = fields.Date(
        string='Dernière maintenance'
    )
    
    date_prochaine_maintenance = fields.Date(
        string='Prochaine maintenance'
    )
    
    active = fields.Boolean(
        string='Actif',
        default=True
    )

    _sql_constraints = [
        ('code_unique', 'UNIQUE(code)', 'Le code de l\'équipement doit être unique'),
    ]


class AudienceType(models.Model):
    _name = 'cour.supreme.audience.type'
    _description = 'Type d\'audience'
    _order = 'sequence, name'

    name = fields.Char(
        string='Nom du type',
        required=True
    )
    
    code = fields.Char(
        string='Code',
        required=True
    )
    
    description = fields.Text(
        string='Description'
    )
    
    sequence = fields.Integer(
        string='Séquence',
        default=10
    )
    
    duree_defaut = fields.Float(
        string='Durée par défaut (heures)',
        default=2.0,
        help="Durée par défaut pour ce type d'audience"
    )
    
    equipements_requis = fields.Many2many(
        'cour.supreme.salle.equipement',
        'type_audience_equipement_rel',
        'type_id',
        'equipement_id',
        string='Équipements requis'
    )
    
    capacite_minimale = fields.Integer(
        string='Capacité minimale',
        default=50,
        help="Capacité minimale de salle requise"
    )
    
    securite_renforcee = fields.Boolean(
        string='Sécurité renforcée requise',
        default=False
    )
    
    enregistrement_obligatoire = fields.Boolean(
        string='Enregistrement obligatoire',
        default=False
    )
    
    public_autorise = fields.Boolean(
        string='Public autorisé',
        default=True
    )
    
    active = fields.Boolean(
        string='Actif',
        default=True
    )

    _sql_constraints = [
        ('code_unique', 'UNIQUE(code)', 'Le code du type d\'audience doit être unique'),
    ]