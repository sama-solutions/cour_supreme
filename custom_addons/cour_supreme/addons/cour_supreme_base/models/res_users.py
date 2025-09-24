# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
import re


class ResUsers(models.Model):
    _inherit = 'res.users'

    # Informations magistrat
    matricule = fields.Char(
        string='Matricule',
        size=20,
        help="Matricule unique du magistrat"
    )
    grade = fields.Selection([
        ('conseiller', 'Conseiller'),
        ('president_chambre', 'Président de Chambre'),
        ('premier_president', 'Premier Président'),
        ('procureur_general', 'Procureur Général'),
        ('avocat_general', 'Avocat Général'),
        ('greffier', 'Greffier'),
        ('greffier_chef', 'Greffier en Chef'),
        ('administrateur', 'Administrateur Système')
    ], string='Grade', help="Grade du magistrat ou fonction")
    
    # Dates importantes
    date_nomination = fields.Date(
        string='Date de nomination',
        help="Date de nomination à la Cour Suprême"
    )
    date_installation = fields.Date(
        string='Date d\'installation',
        help="Date d'installation effective"
    )
    date_fin_mandat = fields.Date(
        string='Date de fin de mandat',
        help="Date de fin de mandat (si applicable)"
    )
    
    # Relations professionnelles
    specialite_ids = fields.Many2many(
        'cour.supreme.specialite',
        'user_specialite_rel',
        'user_id',
        'specialite_id',
        string='Spécialités',
        help="Spécialités juridiques du magistrat"
    )
    formation_ids = fields.Many2many(
        'cour.supreme.formation',
        'formation_magistrat_rel',
        'magistrat_id',
        'formation_id',
        string='Formations',
        help="Formations de jugement dont fait partie le magistrat"
    )
    formation_president_ids = fields.One2many(
        'cour.supreme.formation',
        'president_id',
        string='Formations présidées',
        help="Formations dont ce magistrat est président"
    )
    
    # Informations complémentaires
    bureau = fields.Char(
        string='Bureau',
        help="Numéro ou localisation du bureau"
    )
    telephone_interne = fields.Char(
        string='Téléphone interne',
        help="Numéro de téléphone interne"
    )
    signature_electronique = fields.Binary(
        string='Signature électronique',
        help="Image de la signature pour les documents"
    )
    
    # Statistiques (calculées)
    nb_dossiers_rapporteur = fields.Integer(
        string='Dossiers comme rapporteur',
        compute='_compute_stats_magistrat',
        help="Nombre de dossiers où ce magistrat est rapporteur"
    )
    nb_deliberations = fields.Integer(
        string='Délibérations participées',
        compute='_compute_stats_magistrat',
        help="Nombre de délibérations auxquelles ce magistrat a participé"
    )
    nb_arrets_rediges = fields.Integer(
        string='Arrêts rédigés',
        compute='_compute_stats_magistrat',
        help="Nombre d'arrêts rédigés par ce magistrat"
    )
    
    # Préférences
    langue_preferee = fields.Selection([
        ('fr_FR', 'Français'),
        ('en_US', 'Anglais'),
        ('ar_SA', 'Arabe')
    ], string='Langue préférée', default='fr_FR')
    
    timezone_preferee = fields.Selection(
        '_tz_get',
        string='Fuseau horaire préféré',
        default='Africa/Dakar'
    )
    
    # Sécurité
    derniere_connexion = fields.Datetime(
        string='Dernière connexion',
        readonly=True,
        help="Date et heure de la dernière connexion"
    )
    nb_tentatives_connexion = fields.Integer(
        string='Tentatives de connexion échouées',
        default=0,
        readonly=True,
        help="Nombre de tentatives de connexion échouées consécutives"
    )
    compte_verrouille = fields.Boolean(
        string='Compte verrouillé',
        default=False,
        help="Indique si le compte est temporairement verrouillé"
    )
    
    _sql_constraints = [
        ('unique_matricule', 'UNIQUE(matricule)', 
         'Le matricule doit être unique'),
    ]

    @api.depends('dossier_rapporteur_ids', 'vote_ids', 'arret_redacteur_ids')
    def _compute_stats_magistrat(self):
        """Calcule les statistiques du magistrat"""
        for user in self:
            # Ces calculs seront implémentés avec les autres modules
            user.nb_dossiers_rapporteur = 0
            user.nb_deliberations = 0
            user.nb_arrets_rediges = 0

    @api.constrains('matricule')
    def _check_matricule_format(self):
        """Valide le format du matricule"""
        for user in self:
            if user.matricule:
                # Format: MAG-YYYY-NNNN (ex: MAG-2024-0001)
                if not re.match(r'^MAG-\d{4}-\d{4}$', user.matricule):
                    raise ValidationError(
                        _("Le matricule doit avoir le format MAG-YYYY-NNNN (ex: MAG-2024-0001)")
                    )

    @api.constrains('date_nomination', 'date_installation', 'date_fin_mandat')
    def _check_dates_coherence(self):
        """Vérifie la cohérence des dates"""
        for user in self:
            if user.date_nomination and user.date_installation:
                if user.date_installation < user.date_nomination:
                    raise ValidationError(
                        _("La date d'installation ne peut pas être antérieure à la date de nomination")
                    )
            
            if user.date_fin_mandat and user.date_nomination:
                if user.date_fin_mandat < user.date_nomination:
                    raise ValidationError(
                        _("La date de fin de mandat ne peut pas être antérieure à la date de nomination")
                    )

    @api.model
    def create(self, vals):
        """Override pour générer automatiquement le matricule"""
        if 'matricule' not in vals or not vals['matricule']:
            vals['matricule'] = self._generate_matricule()
        return super().create(vals)

    @api.model
    def _generate_matricule(self):
        """Génère automatiquement un matricule unique"""
        year = fields.Date.today().year
        
        # Trouve le dernier numéro utilisé pour cette année
        last_user = self.search([
            ('matricule', 'like', f'MAG-{year}-%')
        ], order='matricule desc', limit=1)
        
        if last_user and last_user.matricule:
            # Extrait le numéro et l'incrémente
            last_number = int(last_user.matricule.split('-')[-1])
            new_number = last_number + 1
        else:
            new_number = 1
        
        return f"MAG-{year}-{new_number:04d}"

    def name_get(self):
        """Personnalise l'affichage du nom pour inclure le grade"""
        result = []
        for user in self:
            name = user.name
            if user.grade:
                grade_dict = dict(self._fields['grade'].selection)
                grade_name = grade_dict.get(user.grade, user.grade)
                name = f"{grade_name} {name}"
            result.append((user.id, name))
        return result

    def action_view_dossiers_rapporteur(self):
        """Action pour voir les dossiers où l'utilisateur est rapporteur"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Mes dossiers en tant que rapporteur'),
            'res_model': 'cour.supreme.dossier',
            'view_mode': 'tree,form',
            'domain': [('rapporteur_id', '=', self.id)],
            'context': {'default_rapporteur_id': self.id},
        }

    def action_view_deliberations(self):
        """Action pour voir les délibérations de l'utilisateur"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Mes délibérations'),
            'res_model': 'cour.supreme.deliberation',
            'view_mode': 'tree,form',
            'domain': [('magistrats_presents_ids', 'in', [self.id])],
        }

    def action_view_formations(self):
        """Action pour voir les formations de l'utilisateur"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Mes formations'),
            'res_model': 'cour.supreme.formation',
            'view_mode': 'tree,form',
            'domain': [('magistrat_ids', 'in', [self.id])],
        }

    def toggle_compte_verrouille(self):
        """Bascule l'état de verrouillage du compte"""
        for user in self:
            user.compte_verrouille = not user.compte_verrouille
            if not user.compte_verrouille:
                user.nb_tentatives_connexion = 0

    @api.model
    def authenticate(self, db, login, password, user_agent_env):
        """Override pour gérer les tentatives de connexion"""
        try:
            uid = super().authenticate(db, login, password, user_agent_env)
            if uid:
                # Connexion réussie, reset des tentatives
                user = self.browse(uid)
                user.sudo().write({
                    'derniere_connexion': fields.Datetime.now(),
                    'nb_tentatives_connexion': 0,
                    'compte_verrouille': False
                })
            return uid
        except Exception as e:
            # Connexion échouée, incrémenter les tentatives
            user = self.search([('login', '=', login)], limit=1)
            if user:
                tentatives = user.nb_tentatives_connexion + 1
                verrouille = tentatives >= 5  # Verrouillage après 5 tentatives
                user.sudo().write({
                    'nb_tentatives_connexion': tentatives,
                    'compte_verrouille': verrouille
                })
            raise e

    @api.model
    def get_magistrats_by_grade(self, grade):
        """Retourne les magistrats d'un grade donné"""
        return self.search([
            ('grade', '=', grade),
            ('active', '=', True)
        ])

    @api.model
    def get_magistrats_by_formation(self, formation_id):
        """Retourne les magistrats d'une formation donnée"""
        return self.search([
            ('formation_ids', 'in', [formation_id]),
            ('active', '=', True)
        ])

    def is_magistrat(self):
        """Vérifie si l'utilisateur est un magistrat"""
        self.ensure_one()
        return self.grade in ['conseiller', 'president_chambre', 'premier_president', 
                             'procureur_general', 'avocat_general']

    def is_greffier(self):
        """Vérifie si l'utilisateur est un greffier"""
        self.ensure_one()
        return self.grade in ['greffier', 'greffier_chef']

    def can_access_formation(self, formation_id):
        """Vérifie si l'utilisateur peut accéder à une formation"""
        self.ensure_one()
        if self.grade == 'premier_president':
            return True  # Le Premier Président a accès à tout
        return formation_id in self.formation_ids.ids