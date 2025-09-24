# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class DossierPartie(models.Model):
    _name = 'cour.supreme.dossier.partie'
    _description = 'Partie au dossier'
    _order = 'sequence, type_partie, nom'
    _rec_name = 'nom'

    # Relation avec le dossier
    dossier_id = fields.Many2one(
        'cour.supreme.dossier',
        string='Dossier',
        required=True,
        ondelete='cascade'
    )
    
    sequence = fields.Integer(
        string='Séquence',
        default=10,
        help="Ordre d'affichage des parties"
    )
    
    # Type de partie
    type_partie = fields.Selection([
        ('demandeur', 'Demandeur'),
        ('defendeur', 'Défendeur'),
        ('intervenant', 'Intervenant'),
        ('tiers', 'Tiers'),
        ('ministere_public', 'Ministère Public'),
        ('partie_civile', 'Partie Civile'),
        ('prevenu', 'Prévenu'),
        ('civilement_responsable', 'Civilement Responsable'),
    ], string='Type de partie', required=True)
    
    # Informations de la partie
    nom = fields.Char(
        string='Nom / Dénomination',
        required=True,
        help="Nom de la personne physique ou dénomination sociale"
    )
    
    prenoms = fields.Char(
        string='Prénoms',
        help="Prénoms pour les personnes physiques"
    )
    
    type_personne = fields.Selection([
        ('physique', 'Personne physique'),
        ('morale', 'Personne morale'),
        ('etat', 'État'),
        ('collectivite', 'Collectivité'),
    ], string='Type de personne', required=True, default='physique')
    
    # Informations d'identification
    numero_identification = fields.Char(
        string='Numéro d\'identification',
        help="CNI, Passeport, NINEA, etc."
    )
    
    date_naissance = fields.Date(
        string='Date de naissance',
        help="Pour les personnes physiques"
    )
    
    lieu_naissance = fields.Char(
        string='Lieu de naissance',
        help="Pour les personnes physiques"
    )
    
    nationalite = fields.Char(
        string='Nationalité',
        default='Sénégalaise'
    )
    
    profession = fields.Char(
        string='Profession'
    )
    
    # Adresse
    adresse = fields.Text(
        string='Adresse complète'
    )
    
    ville = fields.Char(
        string='Ville'
    )
    
    region = fields.Char(
        string='Région'
    )
    
    pays = fields.Char(
        string='Pays',
        default='Sénégal'
    )
    
    # Contact
    telephone = fields.Char(
        string='Téléphone'
    )
    
    email = fields.Char(
        string='Email'
    )
    
    # Représentation
    avocat_nom = fields.Char(
        string='Nom de l\'avocat'
    )
    
    avocat_barreau = fields.Char(
        string='Barreau'
    )
    
    avocat_telephone = fields.Char(
        string='Téléphone avocat'
    )
    
    avocat_email = fields.Char(
        string='Email avocat'
    )
    
    # Statut
    active = fields.Boolean(
        string='Actif',
        default=True
    )
    
    # Informations complémentaires
    observations = fields.Text(
        string='Observations'
    )
    
    # Champs calculés
    nom_complet = fields.Char(
        string='Nom complet',
        compute='_compute_nom_complet',
        store=True
    )
    
    display_name_with_type = fields.Char(
        string='Affichage avec type',
        compute='_compute_display_name_with_type'
    )

    @api.depends('nom', 'prenoms', 'type_personne')
    def _compute_nom_complet(self):
        """Calcule le nom complet selon le type de personne"""
        for partie in self:
            if partie.type_personne == 'physique' and partie.prenoms:
                partie.nom_complet = f"{partie.prenoms} {partie.nom}"
            else:
                partie.nom_complet = partie.nom

    @api.depends('nom_complet', 'type_partie')
    def _compute_display_name_with_type(self):
        """Calcule l'affichage avec le type de partie"""
        for partie in self:
            type_labels = dict(self._fields['type_partie'].selection)
            type_label = type_labels.get(partie.type_partie, partie.type_partie)
            partie.display_name_with_type = f"{partie.nom_complet} ({type_label})"

    @api.constrains('email')
    def _check_email(self):
        """Valide le format de l'email"""
        for partie in self:
            if partie.email:
                import re
                email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
                if not re.match(email_pattern, partie.email):
                    raise ValidationError(_("Format d'email invalide pour %s") % partie.nom)

    @api.constrains('avocat_email')
    def _check_avocat_email(self):
        """Valide le format de l'email de l'avocat"""
        for partie in self:
            if partie.avocat_email:
                import re
                email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
                if not re.match(email_pattern, partie.avocat_email):
                    raise ValidationError(_("Format d'email invalide pour l'avocat de %s") % partie.nom)

    @api.constrains('date_naissance')
    def _check_date_naissance(self):
        """Valide la date de naissance"""
        for partie in self:
            if partie.date_naissance and partie.date_naissance > fields.Date.today():
                raise ValidationError(_("La date de naissance ne peut pas être dans le futur"))

    def name_get(self):
        """Affichage personnalisé du nom"""
        result = []
        for partie in self:
            result.append((partie.id, partie.display_name_with_type))
        return result

    @api.model
    def _name_search(self, name='', args=None, operator='ilike', limit=100, name_get_uid=None):
        """Recherche personnalisée par nom et prénoms"""
        args = args or []
        if name:
            args = ['|', '|', ('nom', operator, name), ('prenoms', operator, name), ('nom_complet', operator, name)] + args
        return self._search(args, limit=limit, access_rights_uid=name_get_uid)

    @api.model
    def create(self, vals):
        """Override pour créer une action dans le dossier"""
        partie = super().create(vals)
        
        # Créer une action dans le dossier
        if partie.dossier_id:
            partie.dossier_id._create_action(
                'ajout_partie',
                f"Ajout de la partie {partie.nom_complet} ({partie.type_partie})"
            )
        
        return partie

    def write(self, vals):
        """Override pour tracer les modifications"""
        result = super().write(vals)
        
        # Créer une action si modification importante
        if any(field in vals for field in ['nom', 'prenoms', 'type_partie', 'avocat_nom']):
            for partie in self:
                if partie.dossier_id:
                    partie.dossier_id._create_action(
                        'modification_partie',
                        f"Modification de la partie {partie.nom_complet}"
                    )
        
        return result

    def action_view_dossier(self):
        """Action pour voir le dossier associé"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Dossier'),
            'res_model': 'cour.supreme.dossier',
            'res_id': self.dossier_id.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_send_notification(self):
        """Action pour envoyer une notification à la partie"""
        return {
            'type': 'ir.actions.act_window',
            'name': _('Envoyer une notification'),
            'res_model': 'cour.supreme.notification.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_partie_ids': [(6, 0, self.ids)],
                'default_dossier_id': self.dossier_id.id,
            },
        }