# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError
import base64
import hashlib
import logging

_logger = logging.getLogger(__name__)


class DossierPiece(models.Model):
    _name = 'cour.supreme.dossier.piece'
    _description = 'Pièce du dossier'
    _inherit = ['mail.thread', 'cour.supreme.encryption.mixin']
    _order = 'sequence, date_depot desc, nom'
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
        help="Ordre d'affichage des pièces"
    )
    
    # Informations de base
    nom = fields.Char(
        string='Nom de la pièce',
        required=True,
        tracking=True,
        help="Nom descriptif de la pièce"
    )
    
    description = fields.Text(
        string='Description',
        help="Description détaillée de la pièce"
    )
    
    type_piece = fields.Selection([
        ('requete', 'Requête'),
        ('memoire', 'Mémoire'),
        ('conclusions', 'Conclusions'),
        ('jugement', 'Jugement/Arrêt attaqué'),
        ('piece_procedure', 'Pièce de procédure'),
        ('piece_fond', 'Pièce de fond'),
        ('expertise', 'Rapport d\'expertise'),
        ('temoignage', 'Témoignage'),
        ('correspondance', 'Correspondance'),
        ('autre', 'Autre'),
    ], string='Type de pièce', required=True, tracking=True)
    
    sous_type = fields.Char(
        string='Sous-type',
        help="Précision sur le type de pièce"
    )
    
    # Métadonnées du document
    date_depot = fields.Date(
        string='Date de dépôt',
        default=fields.Date.today,
        required=True,
        tracking=True
    )
    
    date_creation_document = fields.Date(
        string='Date de création du document',
        help="Date de création du document original"
    )
    
    auteur = fields.Char(
        string='Auteur',
        help="Auteur ou origine de la pièce"
    )
    
    nb_pages = fields.Integer(
        string='Nombre de pages',
        default=1,
        help="Nombre de pages du document"
    )
    
    # Fichier et stockage
    fichier = fields.Binary(
        string='Fichier',
        help="Fichier numérique de la pièce"
    )
    
    nom_fichier = fields.Char(
        string='Nom du fichier',
        help="Nom original du fichier"
    )
    
    taille_fichier = fields.Integer(
        string='Taille du fichier (octets)',
        compute='_compute_taille_fichier',
        store=True
    )
    
    type_mime = fields.Char(
        string='Type MIME',
        help="Type MIME du fichier"
    )
    
    empreinte_md5 = fields.Char(
        string='Empreinte MD5',
        compute='_compute_empreinte_md5',
        store=True,
        help="Empreinte MD5 pour vérifier l'intégrité"
    )
    
    # Statut et validation
    statut = fields.Selection([
        ('brouillon', 'Brouillon'),
        ('depose', 'Déposé'),
        ('valide', 'Validé'),
        ('rejete', 'Rejeté'),
        ('archive', 'Archivé'),
    ], string='Statut', default='brouillon', tracking=True)
    
    valide = fields.Boolean(
        string='Validé',
        compute='_compute_valide',
        store=True,
        help="Indique si la pièce est validée"
    )
    
    date_validation = fields.Datetime(
        string='Date de validation',
        tracking=True
    )
    
    validateur_id = fields.Many2one(
        'res.users',
        string='Validé par',
        tracking=True
    )
    
    motif_rejet = fields.Text(
        string='Motif de rejet',
        help="Motif en cas de rejet de la pièce"
    )
    
    # Sécurité et confidentialité
    confidentiel = fields.Boolean(
        string='Confidentiel',
        default=False,
        tracking=True,
        help="Indique si la pièce est confidentielle"
    )
    
    niveau_confidentialite = fields.Selection([
        ('public', 'Public'),
        ('interne', 'Usage interne'),
        ('confidentiel', 'Confidentiel'),
        ('secret', 'Secret'),
    ], string='Niveau de confidentialité', default='public')
    
    # Informations complémentaires
    langue = fields.Selection([
        ('fr', 'Français'),
        ('wo', 'Wolof'),
        ('ar', 'Arabe'),
        ('en', 'Anglais'),
        ('autre', 'Autre'),
    ], string='Langue', default='fr')
    
    original = fields.Boolean(
        string='Original',
        default=True,
        help="Indique s'il s'agit de l'original ou d'une copie"
    )
    
    certifie_conforme = fields.Boolean(
        string='Certifié conforme',
        default=False,
        help="Indique si la copie est certifiée conforme"
    )
    
    # Métadonnées système
    user_id = fields.Many2one(
        'res.users',
        string='Déposé par',
        default=lambda self: self.env.user,
        readonly=True
    )
    
    active = fields.Boolean(
        string='Actif',
        default=True
    )
    
    # Champs calculés
    taille_fichier_human = fields.Char(
        string='Taille du fichier',
        compute='_compute_taille_fichier_human',
        help="Taille du fichier en format lisible"
    )
    
    extension_fichier = fields.Char(
        string='Extension',
        compute='_compute_extension_fichier',
        help="Extension du fichier"
    )

    @api.depends('fichier')
    def _compute_taille_fichier(self):
        """Calcule la taille du fichier"""
        for piece in self:
            if piece.fichier:
                # Décoder le base64 pour obtenir la taille réelle
                try:
                    decoded = base64.b64decode(piece.fichier)
                    piece.taille_fichier = len(decoded)
                except:
                    piece.taille_fichier = 0
            else:
                piece.taille_fichier = 0

    @api.depends('fichier')
    def _compute_empreinte_md5(self):
        """Calcule l'empreinte MD5 du fichier"""
        for piece in self:
            if piece.fichier:
                try:
                    decoded = base64.b64decode(piece.fichier)
                    piece.empreinte_md5 = hashlib.md5(decoded).hexdigest()
                except:
                    piece.empreinte_md5 = False
            else:
                piece.empreinte_md5 = False

    @api.depends('statut')
    def _compute_valide(self):
        """Détermine si la pièce est validée"""
        for piece in self:
            piece.valide = piece.statut == 'valide'

    @api.depends('taille_fichier')
    def _compute_taille_fichier_human(self):
        """Formate la taille du fichier en format lisible"""
        for piece in self:
            if piece.taille_fichier:
                size = piece.taille_fichier
                if size < 1024:
                    piece.taille_fichier_human = f"{size} B"
                elif size < 1024 * 1024:
                    piece.taille_fichier_human = f"{size / 1024:.1f} KB"
                elif size < 1024 * 1024 * 1024:
                    piece.taille_fichier_human = f"{size / (1024 * 1024):.1f} MB"
                else:
                    piece.taille_fichier_human = f"{size / (1024 * 1024 * 1024):.1f} GB"
            else:
                piece.taille_fichier_human = "0 B"

    @api.depends('nom_fichier')
    def _compute_extension_fichier(self):
        """Extrait l'extension du fichier"""
        for piece in self:
            if piece.nom_fichier:
                import os
                piece.extension_fichier = os.path.splitext(piece.nom_fichier)[1].lower()
            else:
                piece.extension_fichier = ''

    @api.constrains('nb_pages')
    def _check_nb_pages(self):
        """Valide le nombre de pages"""
        for piece in self:
            if piece.nb_pages < 0:
                raise ValidationError(_("Le nombre de pages ne peut pas être négatif"))

    @api.constrains('taille_fichier')
    def _check_taille_fichier(self):
        """Valide la taille du fichier"""
        max_size = 50 * 1024 * 1024  # 50 MB
        for piece in self:
            if piece.taille_fichier > max_size:
                raise ValidationError(_("La taille du fichier ne peut pas dépasser 50 MB"))

    @api.constrains('date_depot', 'date_creation_document')
    def _check_dates(self):
        """Valide la cohérence des dates"""
        for piece in self:
            if piece.date_creation_document and piece.date_depot:
                if piece.date_creation_document > piece.date_depot:
                    raise ValidationError(_("La date de création du document ne peut pas être postérieure à la date de dépôt"))

    @api.model
    def create(self, vals):
        """Override pour créer une action dans le dossier"""
        piece = super().create(vals)
        
        # Créer une action dans le dossier
        if piece.dossier_id:
            piece.dossier_id._create_action(
                'ajout_piece',
                f"Ajout de la pièce '{piece.nom}' ({piece.type_piece})"
            )
        
        # Chiffrer le fichier si confidentiel
        if piece.confidentiel and piece.fichier:
            piece._encrypt_file()
        
        return piece

    def write(self, vals):
        """Override pour tracer les modifications"""
        # Chiffrer le fichier si devient confidentiel
        if 'confidentiel' in vals and vals['confidentiel']:
            for piece in self:
                if piece.fichier:
                    piece._encrypt_file()
        
        result = super().write(vals)
        
        # Créer une action si modification importante
        if any(field in vals for field in ['nom', 'type_piece', 'statut', 'fichier']):
            for piece in self:
                if piece.dossier_id:
                    piece.dossier_id._create_action(
                        'modification_piece',
                        f"Modification de la pièce '{piece.nom}'"
                    )
        
        return result

    def _encrypt_file(self):
        """Chiffre le fichier si confidentiel"""
        if self.fichier and self.confidentiel:
            try:
                # Utiliser le mixin de chiffrement
                encrypted_content = self.encrypt_field(self.fichier)
                self.fichier = encrypted_content
                _logger.info(f"Fichier chiffré pour la pièce {self.nom}")
            except Exception as e:
                _logger.error(f"Erreur lors du chiffrement du fichier: {e}")

    def action_valider(self):
        """Action de validation de la pièce"""
        for piece in self:
            if piece.statut != 'depose':
                raise UserError(_("Seules les pièces déposées peuvent être validées"))
            
            piece.write({
                'statut': 'valide',
                'date_validation': fields.Datetime.now(),
                'validateur_id': self.env.user.id,
            })
            
            piece.dossier_id._create_action(
                'validation_piece',
                f"Validation de la pièce '{piece.nom}'"
            )

    def action_rejeter(self):
        """Action de rejet de la pièce"""
        return {
            'type': 'ir.actions.act_window',
            'name': _('Motif de rejet'),
            'res_model': 'cour.supreme.piece.reject.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_piece_ids': [(6, 0, self.ids)]},
        }

    def action_deposer(self):
        """Action de dépôt de la pièce"""
        for piece in self:
            if piece.statut != 'brouillon':
                raise UserError(_("Seules les pièces en brouillon peuvent être déposées"))
            
            piece.write({'statut': 'depose'})
            
            piece.dossier_id._create_action(
                'depot_piece',
                f"Dépôt de la pièce '{piece.nom}'"
            )

    def action_telecharger(self):
        """Action de téléchargement du fichier"""
        self.ensure_one()
        
        if not self.fichier:
            raise UserError(_("Aucun fichier attaché à cette pièce"))
        
        # Déchiffrer si nécessaire
        content = self.fichier
        if self.confidentiel:
            try:
                content = self.decrypt_field(content)
            except Exception as e:
                _logger.error(f"Erreur lors du déchiffrement: {e}")
                raise UserError(_("Erreur lors de l'accès au fichier"))
        
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/cour.supreme.dossier.piece/{self.id}/fichier/{self.nom_fichier}?download=true',
            'target': 'self',
        }

    def action_previsualiser(self):
        """Action de prévisualisation du fichier"""
        self.ensure_one()
        
        if not self.fichier:
            raise UserError(_("Aucun fichier attaché à cette pièce"))
        
        # Vérifier les permissions
        if self.confidentiel and not self.env.user.has_group('cour_supreme_base.group_magistrat'):
            raise UserError(_("Vous n'avez pas les permissions pour voir ce fichier confidentiel"))
        
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/cour.supreme.dossier.piece/{self.id}/fichier/{self.nom_fichier}',
            'target': 'new',
        }

    def action_dupliquer(self):
        """Action de duplication de la pièce"""
        self.ensure_one()
        
        copy_vals = {
            'nom': f"{self.nom} (Copie)",
            'statut': 'brouillon',
            'date_validation': False,
            'validateur_id': False,
            'motif_rejet': False,
        }
        
        copy_piece = self.copy(copy_vals)
        
        return {
            'type': 'ir.actions.act_window',
            'name': _('Pièce dupliquée'),
            'res_model': 'cour.supreme.dossier.piece',
            'res_id': copy_piece.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def name_get(self):
        """Affichage personnalisé du nom"""
        result = []
        for piece in self:
            name = piece.nom
            if piece.type_piece:
                type_labels = dict(self._fields['type_piece'].selection)
                type_label = type_labels.get(piece.type_piece, piece.type_piece)
                name = f"[{type_label}] {name}"
            if piece.confidentiel:
                name = f"🔒 {name}"
            result.append((piece.id, name))
        return result

    @api.model
    def _name_search(self, name='', args=None, operator='ilike', limit=100, name_get_uid=None):
        """Recherche personnalisée par nom et description"""
        args = args or []
        if name:
            args = ['|', ('nom', operator, name), ('description', operator, name)] + args
        return self._search(args, limit=limit, access_rights_uid=name_get_uid)

    @api.model
    def get_pieces_by_type(self, dossier_id, type_piece):
        """Retourne les pièces d'un type donné pour un dossier"""
        return self.search([
            ('dossier_id', '=', dossier_id),
            ('type_piece', '=', type_piece),
            ('active', '=', True)
        ])

    @api.model
    def get_statistiques_pieces(self, dossier_id):
        """Retourne les statistiques des pièces d'un dossier"""
        domain = [('dossier_id', '=', dossier_id)]
        
        total = self.search_count(domain)
        validees = self.search_count(domain + [('statut', '=', 'valide')])
        confidentielles = self.search_count(domain + [('confidentiel', '=', True)])
        
        return {
            'total': total,
            'validees': validees,
            'confidentielles': confidentielles,
            'taux_validation': (validees / total * 100) if total > 0 else 0,
        }