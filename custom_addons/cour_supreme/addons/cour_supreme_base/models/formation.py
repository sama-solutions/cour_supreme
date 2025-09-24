# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError
from datetime import datetime, timedelta


class Formation(models.Model):
    _name = 'cour.supreme.formation'
    _description = 'Formation de jugement de la Cour Suprême'
    _order = 'chambre, sequence, name'
    _rec_name = 'name'

    name = fields.Char(
        string='Nom de la formation',
        required=True,
        help="Nom de la formation de jugement"
    )
    code = fields.Char(
        string='Code',
        required=True,
        size=10,
        help="Code unique de la formation (ex: CIV1, PEN2, ADM1)"
    )
    chambre = fields.Selection([
        ('civile', 'Chambre Civile'),
        ('penale', 'Chambre Pénale'),
        ('administrative', 'Chambre Administrative'),
        ('constitutionnelle', 'Chambre Constitutionnelle'),
        ('electorale', 'Chambre Électorale'),
        ('pleniere', 'Assemblée Plénière')
    ], string='Chambre', required=True, help="Chambre de rattachement")
    
    sequence = fields.Integer(
        string='Séquence',
        default=10,
        help="Ordre d'affichage dans la liste"
    )
    active = fields.Boolean(
        string='Actif',
        default=True,
        help="Indique si cette formation est active"
    )
    
    # Composition de la formation
    president_id = fields.Many2one(
        'res.users',
        string='Président de formation',
        domain="[('groups_id', 'in', [ref('cour_supreme_base.group_magistrat')])]",
        help="Magistrat président de cette formation"
    )
    magistrat_ids = fields.Many2many(
        'res.users',
        'formation_magistrat_rel',
        'formation_id',
        'magistrat_id',
        string='Magistrats',
        domain="[('groups_id', 'in', [ref('cour_supreme_base.group_magistrat')])]",
        help="Magistrats membres de cette formation"
    )
    
    # Spécialités traitées
    specialite_ids = fields.Many2many(
        'cour.supreme.specialite',
        'formation_specialite_rel',
        'formation_id',
        'specialite_id',
        string='Spécialités',
        help="Spécialités juridiques traitées par cette formation"
    )
    
    # Configuration
    nb_magistrats_requis = fields.Integer(
        string='Nombre de magistrats requis',
        default=5,
        help="Nombre minimum de magistrats pour délibérer"
    )
    nb_magistrats_quorum = fields.Integer(
        string='Quorum',
        compute='_compute_quorum',
        store=True,
        help="Nombre minimum de magistrats présents pour délibérer"
    )
    
    # Statistiques
    nb_magistrats_total = fields.Integer(
        string='Nombre total de magistrats',
        compute='_compute_stats',
        store=True,
        help="Nombre total de magistrats dans la formation"
    )
    nb_dossiers_en_cours = fields.Integer(
        string='Dossiers en cours',
        compute='_compute_stats_dossiers',
        help="Nombre de dossiers actuellement en traitement"
    )
    nb_dossiers_total = fields.Integer(
        string='Total dossiers',
        compute='_compute_stats_dossiers',
        help="Nombre total de dossiers traités"
    )
    charge_travail = fields.Float(
        string='Charge de travail (%)',
        compute='_compute_charge_travail',
        help="Pourcentage de charge de travail actuelle"
    )
    
    # Dates
    date_creation = fields.Date(
        string='Date de création',
        default=fields.Date.today,
        help="Date de création de la formation"
    )
    date_derniere_seance = fields.Date(
        string='Dernière séance',
        compute='_compute_derniere_seance',
        help="Date de la dernière séance de délibération"
    )
    
    _sql_constraints = [
        ('unique_code', 'UNIQUE(code)', 'Le code de formation doit être unique'),
        ('unique_name_chambre', 'UNIQUE(name, chambre)', 
         'Le nom de formation doit être unique par chambre'),
        ('check_nb_magistrats_requis', 'CHECK(nb_magistrats_requis > 0)', 
         'Le nombre de magistrats requis doit être positif'),
    ]

    @api.depends('nb_magistrats_requis')
    def _compute_quorum(self):
        """Calcule le quorum nécessaire (majorité simple)"""
        for formation in self:
            formation.nb_magistrats_quorum = (formation.nb_magistrats_requis // 2) + 1

    @api.depends('magistrat_ids')
    def _compute_stats(self):
        """Calcule les statistiques de la formation"""
        for formation in self:
            formation.nb_magistrats_total = len(formation.magistrat_ids)

    def _compute_stats_dossiers(self):
        """Calcule les statistiques des dossiers"""
        for formation in self:
            # Ces calculs seront implémentés quand le module dossiers sera créé
            formation.nb_dossiers_en_cours = 0
            formation.nb_dossiers_total = 0

    @api.depends('nb_dossiers_en_cours')
    def _compute_charge_travail(self):
        """Calcule la charge de travail en pourcentage"""
        for formation in self:
            # Formule simple : nb_dossiers_en_cours / capacité_max * 100
            # Capacité max estimée à 50 dossiers par formation
            capacite_max = 50
            if formation.nb_dossiers_en_cours:
                formation.charge_travail = min(
                    (formation.nb_dossiers_en_cours / capacite_max) * 100, 100
                )
            else:
                formation.charge_travail = 0.0

    def _compute_derniere_seance(self):
        """Calcule la date de la dernière séance"""
        for formation in self:
            # Sera implémenté avec le module délibérations
            formation.date_derniere_seance = False

    @api.constrains('president_id', 'magistrat_ids')
    def _check_president_in_magistrats(self):
        """Vérifie que le président fait partie des magistrats"""
        for formation in self:
            if formation.president_id and formation.president_id not in formation.magistrat_ids:
                raise ValidationError(
                    _("Le président de formation doit faire partie des magistrats de la formation")
                )

    @api.constrains('magistrat_ids', 'nb_magistrats_requis')
    def _check_nb_magistrats_suffisant(self):
        """Vérifie qu'il y a assez de magistrats dans la formation"""
        for formation in self:
            if len(formation.magistrat_ids) < formation.nb_magistrats_requis:
                raise ValidationError(
                    _("La formation doit avoir au moins %d magistrats (actuellement %d)") %
                    (formation.nb_magistrats_requis, len(formation.magistrat_ids))
                )

    @api.constrains('specialite_ids', 'chambre')
    def _check_specialites_chambre(self):
        """Vérifie que les spécialités correspondent à la chambre"""
        for formation in self:
            if formation.specialite_ids and formation.chambre != 'pleniere':
                specialites_autres_chambres = formation.specialite_ids.filtered(
                    lambda s: s.chambre != formation.chambre
                )
                if specialites_autres_chambres:
                    raise ValidationError(
                        _("Les spécialités doivent appartenir à la même chambre que la formation")
                    )

    def name_get(self):
        """Personnalise l'affichage du nom"""
        result = []
        for formation in self:
            name = f"[{formation.code}] {formation.name}"
            if formation.chambre:
                chambre_dict = dict(self._fields['chambre'].selection)
                name += f" ({chambre_dict.get(formation.chambre, formation.chambre)})"
            result.append((formation.id, name))
        return result

    @api.model
    def _name_search(self, name, args=None, operator='ilike', limit=100, name_get_uid=None):
        """Améliore la recherche par nom pour inclure le code"""
        args = args or []
        if name:
            domain = ['|', ('code', operator, name), ('name', operator, name)]
            formations = self._search(domain + args, limit=limit, access_rights_uid=name_get_uid)
            return formations
        return super()._name_search(name, args, operator, limit, name_get_uid)

    def action_view_magistrats(self):
        """Action pour voir les magistrats de la formation"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Magistrats - %s') % self.name,
            'res_model': 'res.users',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', self.magistrat_ids.ids)],
            'context': {'default_formation_ids': [(6, 0, [self.id])]},
        }

    def action_view_dossiers(self):
        """Action pour voir les dossiers de la formation"""
        self.ensure_one()
        # Sera implémenté avec le module dossiers
        return {
            'type': 'ir.actions.act_window',
            'name': _('Dossiers - %s') % self.name,
            'res_model': 'cour.supreme.dossier',
            'view_mode': 'tree,form',
            'domain': [('formation_id', '=', self.id)],
            'context': {'default_formation_id': self.id},
        }

    def action_planifier_seance(self):
        """Action pour planifier une séance de délibération"""
        self.ensure_one()
        # Sera implémenté avec le module délibérations
        return {
            'type': 'ir.actions.act_window',
            'name': _('Planifier une séance - %s') % self.name,
            'res_model': 'cour.supreme.deliberation',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_formation_id': self.id},
        }

    @api.model
    def get_formations_disponibles(self, specialite_id=None, chambre=None):
        """Retourne les formations disponibles selon les critères"""
        domain = [('active', '=', True)]
        
        if specialite_id:
            domain.append(('specialite_ids', 'in', [specialite_id]))
        
        if chambre:
            domain.append(('chambre', '=', chambre))
            
        return self.search(domain)

    def get_charge_travail_color(self):
        """Retourne la couleur selon la charge de travail"""
        self.ensure_one()
        if self.charge_travail < 50:
            return 'success'  # Vert
        elif self.charge_travail < 80:
            return 'warning'  # Orange
        else:
            return 'danger'   # Rouge

    def check_disponibilite_magistrats(self, date_seance):
        """Vérifie la disponibilité des magistrats pour une date donnée"""
        self.ensure_one()
        # Logique à implémenter avec le module délibérations
        return True