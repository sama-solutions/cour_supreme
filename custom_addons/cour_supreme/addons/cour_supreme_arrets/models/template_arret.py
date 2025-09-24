# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError
import json
import logging

_logger = logging.getLogger(__name__)


class TemplateArret(models.Model):
    _name = 'cour.supreme.arret.template'
    _description = 'Template d\'arrêt'
    _order = 'chambre, type_arret, sequence, name'

    name = fields.Char(
        string='Nom du template',
        required=True,
        help="Nom descriptif du template"
    )
    
    code = fields.Char(
        string='Code',
        required=True,
        help="Code unique du template"
    )
    
    description = fields.Text(
        string='Description',
        help="Description du template et de son utilisation"
    )
    
    # Classification
    chambre = fields.Selection([
        ('civile', 'Chambre Civile'),
        ('penale', 'Chambre Pénale'),
        ('administrative', 'Chambre Administrative'),
        ('constitutionnelle', 'Chambre Constitutionnelle'),
        ('electorale', 'Chambre Électorale'),
        ('toutes', 'Toutes les chambres'),
    ], string='Chambre', required=True, default='toutes')
    
    type_arret = fields.Selection([
        ('arret_cassation', 'Arrêt de cassation'),
        ('arret_rejet', 'Arrêt de rejet'),
        ('arret_cassation_partielle', 'Arrêt de cassation partielle'),
        ('arret_cassation_sans_renvoi', 'Arrêt de cassation sans renvoi'),
        ('arret_cassation_avec_renvoi', 'Arrêt de cassation avec renvoi'),
        ('arret_non_lieu', 'Arrêt de non-lieu à cassation'),
        ('arret_annulation', 'Arrêt d\'annulation'),
        ('decision_conformite', 'Décision de conformité'),
        ('decision_non_conformite', 'Décision de non-conformité'),
        ('decision_irrecevabilite', 'Décision d\'irrecevabilité'),
        ('avis_consultatif', 'Avis consultatif'),
        ('decision_electorale', 'Décision électorale'),
        ('tous', 'Tous types'),
    ], string='Type d\'arrêt', required=True, default='tous')
    
    sequence = fields.Integer(
        string='Séquence',
        default=10,
        help="Ordre d'affichage"
    )
    
    # Structure du template
    structure_json = fields.Text(
        string='Structure JSON',
        required=True,
        help="Structure du template en format JSON"
    )
    
    # Sections du template
    section_ids = fields.One2many(
        'cour.supreme.arret.template.section',
        'template_id',
        string='Sections'
    )
    
    # Clauses prédéfinies
    clause_ids = fields.One2many(
        'cour.supreme.arret.template.clause',
        'template_id',
        string='Clauses prédéfinies'
    )
    
    # Template HTML
    template_html = fields.Html(
        string='Template HTML',
        help="Template HTML pour la génération"
    )
    
    # CSS personnalisé
    css_personnalise = fields.Text(
        string='CSS personnalisé',
        help="CSS personnalisé pour ce template"
    )
    
    # Configuration
    active = fields.Boolean(
        string='Actif',
        default=True
    )
    
    par_defaut = fields.Boolean(
        string='Template par défaut',
        default=False,
        help="Template utilisé par défaut pour ce type d'arrêt"
    )
    
    # Statistiques d'utilisation
    nb_utilisations = fields.Integer(
        string='Nombre d\'utilisations',
        compute='_compute_nb_utilisations',
        help="Nombre de fois que ce template a été utilisé"
    )
    
    derniere_utilisation = fields.Datetime(
        string='Dernière utilisation',
        compute='_compute_derniere_utilisation',
        help="Date de dernière utilisation"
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
    
    _sql_constraints = [
        ('code_unique', 'UNIQUE(code)', 'Le code du template doit être unique'),
        ('unique_defaut_par_type', 'UNIQUE(chambre, type_arret, par_defaut) WHERE par_defaut = true',
         'Il ne peut y avoir qu\'un seul template par défaut par type d\'arrêt et chambre'),
    ]

    @api.depends('template_id')
    def _compute_nb_utilisations(self):
        """Calcule le nombre d'utilisations du template"""
        for template in self:
            template.nb_utilisations = self.env['cour.supreme.arret'].search_count([
                ('template_id', '=', template.id)
            ])

    @api.depends('template_id')
    def _compute_derniere_utilisation(self):
        """Calcule la date de dernière utilisation"""
        for template in self:
            dernier_arret = self.env['cour.supreme.arret'].search([
                ('template_id', '=', template.id)
            ], order='date_redaction desc', limit=1)
            
            template.derniere_utilisation = dernier_arret.date_redaction if dernier_arret else False

    @api.constrains('structure_json')
    def _check_structure_json(self):
        """Valide la structure JSON"""
        for template in self:
            if template.structure_json:
                try:
                    json.loads(template.structure_json)
                except json.JSONDecodeError:
                    raise ValidationError(_("La structure JSON n'est pas valide"))

    @api.model
    def get_template_par_defaut(self, chambre, type_arret):
        """Retourne le template par défaut pour un type d'arrêt et une chambre"""
        template = self.search([
            ('chambre', 'in', [chambre, 'toutes']),
            ('type_arret', 'in', [type_arret, 'tous']),
            ('par_defaut', '=', True),
            ('active', '=', True)
        ], limit=1)
        
        if not template:
            # Chercher un template générique
            template = self.search([
                ('chambre', '=', 'toutes'),
                ('type_arret', '=', 'tous'),
                ('active', '=', True)
            ], limit=1)
        
        return template

    def action_dupliquer(self):
        """Action de duplication du template"""
        self.ensure_one()
        
        nouveau_template = self.copy({
            'name': f"{self.name} (Copie)",
            'code': f"{self.code}_copy",
            'par_defaut': False,
        })
        
        return {
            'type': 'ir.actions.act_window',
            'name': _('Template dupliqué'),
            'res_model': 'cour.supreme.arret.template',
            'res_id': nouveau_template.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_previsualiser(self):
        """Action de prévisualisation du template"""
        self.ensure_one()
        
        return {
            'type': 'ir.actions.act_window',
            'name': _('Prévisualisation du template'),
            'res_model': 'cour.supreme.arret.template.preview.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_template_id': self.id},
        }

    def generer_arret_depuis_template(self, dossier_id, deliberation_id=None):
        """Génère un arrêt depuis ce template"""
        self.ensure_one()
        
        dossier = self.env['cour.supreme.dossier'].browse(dossier_id)
        
        # Données de base pour l'arrêt
        arret_vals = {
            'dossier_id': dossier_id,
            'deliberation_id': deliberation_id,
            'template_id': self.id,
            'titre': f"Arrêt {dossier.numero}",
            'type_arret': self.type_arret if self.type_arret != 'tous' else 'arret_cassation',
            'president_id': dossier.formation_id.president_id.id if dossier.formation_id else False,
            'rapporteur_id': dossier.magistrat_rapporteur_id.id,
            'greffier_id': dossier.greffier_id.id,
        }
        
        # Générer le contenu depuis le template
        if self.structure_json:
            try:
                structure = json.loads(self.structure_json)
                contenu_genere = self._generer_contenu_depuis_structure(structure, dossier, deliberation_id)
                arret_vals.update(contenu_genere)
            except Exception as e:
                _logger.error(f"Erreur lors de la génération depuis template: {e}")
        
        return self.env['cour.supreme.arret'].create(arret_vals)

    def _generer_contenu_depuis_structure(self, structure, dossier, deliberation_id=None):
        """Génère le contenu de l'arrêt depuis la structure du template"""
        contenu = {}
        
        # Récupérer la délibération si fournie
        deliberation = None
        if deliberation_id:
            deliberation = self.env['cour.supreme.deliberation'].browse(deliberation_id)
        
        # Générer chaque section
        for section_name, section_config in structure.items():
            if section_name == 'expose_faits':
                contenu['expose_faits'] = self._generer_expose_faits(dossier, section_config)
            elif section_name == 'moyens_parties':
                contenu['moyens_parties'] = self._generer_moyens_parties(dossier, section_config)
            elif section_name == 'motivation':
                contenu['motivation'] = self._generer_motivation(dossier, deliberation, section_config)
            elif section_name == 'dispositif':
                contenu['dispositif'] = self._generer_dispositif(dossier, deliberation, section_config)
        
        return contenu

    def _generer_expose_faits(self, dossier, config):
        """Génère l'exposé des faits"""
        expose = f"""
        <h3>EXPOSÉ DES FAITS</h3>
        <p>Par arrêt du {dossier.date_decision_origine or 'date non précisée'}, 
        {dossier.juridiction_origine or 'la juridiction d\'origine'} a rendu une décision 
        dans l'affaire opposant {self._get_parties_string(dossier)}.</p>
        
        <p>{dossier.resume or 'Résumé des faits à compléter...'}</p>
        
        <p>Un pourvoi en cassation a été formé contre cette décision le 
        {dossier.date_enregistrement or 'date à préciser'}.</p>
        """
        return expose

    def _generer_moyens_parties(self, dossier, config):
        """Génère les moyens des parties"""
        moyens = """
        <h3>MOYENS DES PARTIES</h3>
        <p><strong>Le demandeur soutient que :</strong></p>
        <ul>
            <li>Moyen à compléter...</li>
            <li>Moyen à compléter...</li>
        </ul>
        
        <p><strong>Le défendeur répond que :</strong></p>
        <ul>
            <li>Réponse à compléter...</li>
            <li>Réponse à compléter...</li>
        </ul>
        """
        return moyens

    def _generer_motivation(self, dossier, deliberation, config):
        """Génère la motivation"""
        motivation = """
        <h3>MOTIVATION</h3>
        <p>Attendu que...</p>
        <p>Considérant que...</p>
        <p>Mais attendu que...</p>
        """
        
        if deliberation:
            questions_droit = deliberation._get_decrypted_field('questions_droit')
            if questions_droit:
                motivation += f"<p>Sur les questions de droit soulevées :</p><p>{questions_droit}</p>"
        
        return motivation

    def _generer_dispositif(self, dossier, deliberation, config):
        """Génère le dispositif"""
        dispositif = """
        <h3>DISPOSITIF</h3>
        <p>PAR CES MOTIFS,</p>
        <p>LA COUR SUPRÊME,</p>
        <p>[DISPOSITIF À COMPLÉTER]</p>
        """
        return dispositif

    def _get_parties_string(self, dossier):
        """Retourne une chaîne des parties"""
        parties = dossier.partie_ids
        if not parties:
            return "les parties"
        
        demandeurs = parties.filtered(lambda p: p.type_partie == 'demandeur')
        defendeurs = parties.filtered(lambda p: p.type_partie == 'defendeur')
        
        parties_str = ""
        if demandeurs:
            parties_str += ", ".join(demandeurs.mapped('nom'))
        if defendeurs:
            if parties_str:
                parties_str += " et "
            parties_str += ", ".join(defendeurs.mapped('nom'))
        
        return parties_str or "les parties"


class TemplateArretSection(models.Model):
    _name = 'cour.supreme.arret.template.section'
    _description = 'Section de template d\'arrêt'
    _order = 'sequence, name'

    template_id = fields.Many2one(
        'cour.supreme.arret.template',
        string='Template',
        required=True,
        ondelete='cascade'
    )
    
    name = fields.Char(
        string='Nom de la section',
        required=True
    )
    
    code = fields.Char(
        string='Code',
        required=True,
        help="Code technique de la section"
    )
    
    sequence = fields.Integer(
        string='Séquence',
        default=10
    )
    
    obligatoire = fields.Boolean(
        string='Obligatoire',
        default=True,
        help="Indique si cette section est obligatoire"
    )
    
    contenu_defaut = fields.Html(
        string='Contenu par défaut',
        help="Contenu par défaut de cette section"
    )
    
    aide_redaction = fields.Text(
        string='Aide à la rédaction',
        help="Conseils pour rédiger cette section"
    )


class TemplateArretClause(models.Model):
    _name = 'cour.supreme.arret.template.clause'
    _description = 'Clause prédéfinie de template'
    _order = 'categorie, sequence, name'

    template_id = fields.Many2one(
        'cour.supreme.arret.template',
        string='Template',
        required=True,
        ondelete='cascade'
    )
    
    name = fields.Char(
        string='Nom de la clause',
        required=True
    )
    
    categorie = fields.Selection([
        ('introduction', 'Introduction'),
        ('faits', 'Exposé des faits'),
        ('moyens', 'Moyens des parties'),
        ('motivation', 'Motivation'),
        ('dispositif', 'Dispositif'),
        ('conclusion', 'Conclusion'),
    ], string='Catégorie', required=True)
    
    sequence = fields.Integer(
        string='Séquence',
        default=10
    )
    
    contenu = fields.Html(
        string='Contenu de la clause',
        required=True
    )
    
    variables = fields.Text(
        string='Variables disponibles',
        help="Variables qui peuvent être utilisées dans cette clause"
    )
    
    frequence_utilisation = fields.Integer(
        string='Fréquence d\'utilisation',
        default=0,
        help="Nombre de fois que cette clause a été utilisée"
    )