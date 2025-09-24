# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
import re


class Specialite(models.Model):
    _name = 'cour.supreme.specialite'
    _description = 'Spécialités juridiques de la Cour Suprême'
    _order = 'chambre, sequence, name'
    _rec_name = 'name'

    name = fields.Char(
        string='Nom de la spécialité',
        required=True,
        translate=True,
        help="Nom de la spécialité juridique"
    )
    code = fields.Char(
        string='Code',
        required=True,
        size=10,
        help="Code unique de la spécialité (ex: CIV, PEN, ADM)"
    )
    description = fields.Text(
        string='Description',
        translate=True,
        help="Description détaillée de la spécialité"
    )
    chambre = fields.Selection([
        ('civile', 'Chambre Civile'),
        ('penale', 'Chambre Pénale'),
        ('administrative', 'Chambre Administrative'),
        ('constitutionnelle', 'Chambre Constitutionnelle'),
        ('electorale', 'Chambre Électorale')
    ], string='Chambre', required=True, help="Chambre de rattachement")
    
    sequence = fields.Integer(
        string='Séquence',
        default=10,
        help="Ordre d'affichage dans la liste"
    )
    active = fields.Boolean(
        string='Actif',
        default=True,
        help="Indique si cette spécialité est active"
    )
    
    # Relations
    formation_ids = fields.Many2many(
        'cour.supreme.formation',
        'formation_specialite_rel',
        'specialite_id',
        'formation_id',
        string='Formations',
        help="Formations de jugement traitant cette spécialité"
    )
    magistrat_ids = fields.Many2many(
        'res.users',
        'user_specialite_rel',
        'specialite_id',
        'user_id',
        string='Magistrats spécialisés',
        help="Magistrats ayant cette spécialité"
    )
    
    # Champs calculés
    nb_formations = fields.Integer(
        string='Nombre de formations',
        compute='_compute_stats',
        store=True,
        help="Nombre de formations traitant cette spécialité"
    )
    nb_magistrats = fields.Integer(
        string='Nombre de magistrats',
        compute='_compute_stats',
        store=True,
        help="Nombre de magistrats spécialisés"
    )
    
    _sql_constraints = [
        ('unique_code', 'UNIQUE(code)', 'Le code de spécialité doit être unique'),
        ('unique_name_chambre', 'UNIQUE(name, chambre)', 
         'Le nom de spécialité doit être unique par chambre'),
    ]

    @api.depends('formation_ids', 'magistrat_ids')
    def _compute_stats(self):
        """Calcule les statistiques de la spécialité"""
        for specialite in self:
            specialite.nb_formations = len(specialite.formation_ids)
            specialite.nb_magistrats = len(specialite.magistrat_ids)

    @api.constrains('code')
    def _check_code_format(self):
        """Valide le format du code de spécialité"""
        for specialite in self:
            if specialite.code:
                # Le code doit être en majuscules et ne contenir que des lettres
                if not re.match(r'^[A-Z]{2,10}$', specialite.code):
                    raise ValidationError(
                        _("Le code doit contenir uniquement des lettres majuscules (2-10 caractères)")
                    )

    @api.model
    def create(self, vals):
        """Override pour formater le code automatiquement"""
        if 'code' in vals and vals['code']:
            vals['code'] = vals['code'].upper().strip()
        return super().create(vals)

    def write(self, vals):
        """Override pour formater le code automatiquement"""
        if 'code' in vals and vals['code']:
            vals['code'] = vals['code'].upper().strip()
        return super().write(vals)

    def name_get(self):
        """Personnalise l'affichage du nom"""
        result = []
        for specialite in self:
            name = f"[{specialite.code}] {specialite.name}"
            if specialite.chambre:
                chambre_dict = dict(self._fields['chambre'].selection)
                name += f" ({chambre_dict.get(specialite.chambre, specialite.chambre)})"
            result.append((specialite.id, name))
        return result

    @api.model
    def _name_search(self, name, args=None, operator='ilike', limit=100, name_get_uid=None):
        """Améliore la recherche par nom pour inclure le code"""
        args = args or []
        if name:
            # Recherche par code ou par nom
            domain = ['|', ('code', operator, name), ('name', operator, name)]
            specialites = self._search(domain + args, limit=limit, access_rights_uid=name_get_uid)
            return specialites
        return super()._name_search(name, args, operator, limit, name_get_uid)

    def toggle_active(self):
        """Bascule l'état actif/inactif"""
        for specialite in self:
            specialite.active = not specialite.active
        return True

    @api.model
    def get_specialites_by_chambre(self, chambre):
        """Retourne les spécialités d'une chambre donnée"""
        return self.search([('chambre', '=', chambre), ('active', '=', True)])

    def action_view_formations(self):
        """Action pour voir les formations liées à cette spécialité"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Formations - %s') % self.name,
            'res_model': 'cour.supreme.formation',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', self.formation_ids.ids)],
            'context': {'default_specialite_ids': [(6, 0, [self.id])]},
        }

    def action_view_magistrats(self):
        """Action pour voir les magistrats spécialisés"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Magistrats spécialisés - %s') % self.name,
            'res_model': 'res.users',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', self.magistrat_ids.ids)],
            'context': {'default_specialite_ids': [(6, 0, [self.id])]},
        }