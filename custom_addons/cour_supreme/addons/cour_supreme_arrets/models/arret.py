# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError, AccessError
from datetime import datetime, timedelta
import json
import logging
import re
from markupsafe import Markup

_logger = logging.getLogger(__name__)


class ArretDecision(models.Model):
    _name = 'cour.supreme.arret'
    _description = 'Arrêt ou Décision de la Cour Suprême'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'cour.supreme.encryption.mixin']
    _order = 'date_arret desc, numero desc'
    _rec_name = 'numero'

    # Informations de base
    numero = fields.Char(
        string='Numéro d\'arrêt',
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: _('Nouveau'),
        help="Numéro unique de l'arrêt généré automatiquement"
    )
    
    numero_rg = fields.Char(
        string='Numéro RG',
        help="Numéro du registre général"
    )
    
    titre = fields.Char(
        string='Titre de l\'arrêt',
        required=True,
        tracking=True,
        help="Titre descriptif de l'arrêt"
    )
    
    # Relation avec le dossier et la délibération
    dossier_id = fields.Many2one(
        'cour.supreme.dossier',
        string='Dossier',
        required=True,
        domain="[('statut', 'in', ['juge', 'notifie'])]",
        tracking=True
    )
    
    deliberation_id = fields.Many2one(
        'cour.supreme.deliberation',
        string='Délibération',
        domain="[('statut', '=', 'terminee')]",
        tracking=True,
        help="Délibération ayant donné lieu à cet arrêt"
    )
    
    # Classification
    chambre = fields.Selection(
        related='dossier_id.chambre',
        string='Chambre',
        store=True,
        readonly=True
    )
    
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
        ('autre', 'Autre'),
    ], string='Type d\'arrêt', required=True, tracking=True)
    
    sous_type = fields.Char(
        string='Sous-type',
        help="Précision sur le type d'arrêt"
    )
    
    # Dates importantes
    date_arret = fields.Date(
        string='Date de l\'arrêt',
        required=True,
        default=fields.Date.today,
        tracking=True
    )
    
    date_redaction = fields.Datetime(
        string='Date de rédaction',
        default=fields.Datetime.now,
        tracking=True
    )
    
    date_signature = fields.Datetime(
        string='Date de signature',
        tracking=True
    )
    
    date_publication = fields.Date(
        string='Date de publication',
        tracking=True
    )
    
    date_notification = fields.Date(
        string='Date de notification',
        tracking=True
    )
    
    # Formation et participants
    formation_id = fields.Many2one(
        related='dossier_id.formation_id',
        string='Formation de jugement',
        store=True,
        readonly=True
    )
    
    president_id = fields.Many2one(
        'res.users',
        string='Président',
        required=True,
        domain="[('grade', 'in', ['premier_president', 'president_chambre'])]",
        tracking=True
    )
    
    rapporteur_id = fields.Many2one(
        'res.users',
        string='Magistrat rapporteur',
        required=True,
        domain="[('grade', 'in', ['conseiller', 'president_chambre'])]",
        tracking=True
    )
    
    greffier_id = fields.Many2one(
        'res.users',
        string='Greffier',
        required=True,
        domain="[('grade', 'in', ['greffier', 'greffier_chef'])]",
        tracking=True
    )
    
    magistrat_ids = fields.Many2many(
        'res.users',
        'arret_magistrat_rel',
        'arret_id',
        'magistrat_id',
        string='Magistrats ayant siégé',
        domain="[('grade', 'in', ['conseiller', 'president_chambre', 'premier_president'])]"
    )
    
    # Contenu de l'arrêt
    template_id = fields.Many2one(
        'cour.supreme.arret.template',
        string='Template utilisé',
        help="Template utilisé pour la rédaction"
    )
    
    expose_faits = fields.Html(
        string='Exposé des faits',
        help="Exposé factuel de l'affaire"
    )
    
    expose_faits_encrypted = fields.Text(
        string='Exposé des faits (chiffré)',
        help="Version chiffrée de l'exposé des faits"
    )
    
    moyens_parties = fields.Html(
        string='Moyens des parties',
        help="Moyens soulevés par les parties"
    )
    
    moyens_parties_encrypted = fields.Text(
        string='Moyens des parties (chiffré)',
        help="Version chiffrée des moyens des parties"
    )
    
    motivation = fields.Html(
        string='Motivation',
        required=True,
        help="Motivation juridique de la décision"
    )
    
    motivation_encrypted = fields.Text(
        string='Motivation (chiffrée)',
        help="Version chiffrée de la motivation"
    )
    
    dispositif = fields.Html(
        string='Dispositif',
        required=True,
        help="Dispositif de l'arrêt (décision finale)"
    )
    
    dispositif_encrypted = fields.Text(
        string='Dispositif (chiffré)',
        help="Version chiffrée du dispositif"
    )
    
    # Références juridiques
    references_juridiques = fields.Text(
        string='Références juridiques',
        help="Textes de loi, jurisprudence, doctrine cités"
    )
    
    mots_cles = fields.Char(
        string='Mots-clés',
        help="Mots-clés pour l'indexation (séparés par des virgules)"
    )
    
    resume = fields.Text(
        string='Résumé',
        help="Résumé de l'arrêt pour publication"
    )
    
    # Statut et workflow
    statut = fields.Selection([
        ('brouillon', 'Brouillon'),
        ('en_redaction', 'En rédaction'),
        ('en_revision', 'En révision'),
        ('pret_signature', 'Prêt pour signature'),
        ('signe', 'Signé'),
        ('pret_publication', 'Prêt pour publication'),
        ('publie', 'Publié'),
        ('notifie', 'Notifié'),
        ('archive', 'Archivé'),
        ('annule', 'Annulé'),
    ], string='Statut', default='brouillon', required=True, tracking=True)
    
    version = fields.Integer(
        string='Version',
        default=1,
        help="Numéro de version de l'arrêt"
    )
    
    # Publication
    publication_ids = fields.One2many(
        'cour.supreme.arret.publication',
        'arret_id',
        string='Publications'
    )
    
    publie_bulletin = fields.Boolean(
        string='Publié au bulletin',
        default=False,
        help="Indique si l'arrêt est publié au bulletin officiel"
    )
    
    publie_web = fields.Boolean(
        string='Publié sur le web',
        default=False,
        help="Indique si l'arrêt est publié sur le site web"
    )
    
    anonymise = fields.Boolean(
        string='Anonymisé',
        default=False,
        help="Indique si l'arrêt a été anonymisé pour publication"
    )
    
    # Signature électronique
    signature_ids = fields.One2many(
        'cour.supreme.arret.signature',
        'arret_id',
        string='Signatures'
    )
    
    nb_signatures_requises = fields.Integer(
        string='Signatures requises',
        compute='_compute_nb_signatures_requises',
        help="Nombre de signatures requises selon le type d'arrêt"
    )
    
    nb_signatures_obtenues = fields.Integer(
        string='Signatures obtenues',
        compute='_compute_nb_signatures_obtenues',
        help="Nombre de signatures déjà obtenues"
    )
    
    signatures_completes = fields.Boolean(
        string='Signatures complètes',
        compute='_compute_signatures_completes',
        help="Indique si toutes les signatures requises sont obtenues"
    )
    
    # Champs calculés
    nb_pages = fields.Integer(
        string='Nombre de pages',
        compute='_compute_nb_pages',
        help="Nombre de pages estimé de l'arrêt"
    )
    
    taille_contenu = fields.Integer(
        string='Taille du contenu',
        compute='_compute_taille_contenu',
        help="Taille du contenu en caractères"
    )
    
    delai_redaction = fields.Integer(
        string='Délai de rédaction (jours)',
        compute='_compute_delai_redaction',
        help="Nombre de jours depuis le début de la rédaction"
    )
    
    # Métadonnées
    redacteur_id = fields.Many2one(
        'res.users',
        string='Rédacteur',
        default=lambda self: self.env.user,
        tracking=True
    )
    
    user_id = fields.Many2one(
        'res.users',
        string='Créé par',
        default=lambda self: self.env.user,
        readonly=True
    )
    
    company_id = fields.Many2one(
        'res.company',
        string='Société',
        default=lambda self: self.env.company
    )
    
    active = fields.Boolean(
        string='Actif',
        default=True
    )
    
    # Contraintes SQL
    _sql_constraints = [
        ('numero_unique', 'UNIQUE(numero)', 'Le numéro d\'arrêt doit être unique'),
        ('version_positive', 'CHECK(version > 0)', 'La version doit être positive'),
        ('date_coherence', 'CHECK(date_arret >= date_redaction::date)', 
         'La date d\'arrêt doit être postérieure à la date de rédaction'),
    ]

    @api.depends('type_arret', 'chambre')
    def _compute_nb_signatures_requises(self):
        """Calcule le nombre de signatures requises selon le type d'arrêt"""
        for arret in self:
            Config = self.env['cour.supreme.config']
            param_key = f'cour_supreme.signature.niveaux.{arret.type_arret}'
            signataires = Config.get_param(param_key, ['rapporteur', 'president_formation', 'greffier'])
            if isinstance(signataires, str):
                try:
                    signataires = json.loads(signataires)
                except:
                    signataires = ['rapporteur', 'president_formation', 'greffier']
            arret.nb_signatures_requises = len(signataires)

    @api.depends('signature_ids')
    def _compute_nb_signatures_obtenues(self):
        """Calcule le nombre de signatures obtenues"""
        for arret in self:
            arret.nb_signatures_obtenues = len(arret.signature_ids.filtered(lambda s: s.statut == 'signee'))

    @api.depends('nb_signatures_requises', 'nb_signatures_obtenues')
    def _compute_signatures_completes(self):
        """Détermine si toutes les signatures sont obtenues"""
        for arret in self:
            arret.signatures_completes = arret.nb_signatures_obtenues >= arret.nb_signatures_requises

    @api.depends('motivation', 'dispositif', 'expose_faits', 'moyens_parties')
    def _compute_nb_pages(self):
        """Estime le nombre de pages de l'arrêt"""
        for arret in self:
            # Estimation basée sur 2500 caractères par page
            contenu_total = ''
            if arret.expose_faits:
                contenu_total += arret.expose_faits
            if arret.moyens_parties:
                contenu_total += arret.moyens_parties
            if arret.motivation:
                contenu_total += arret.motivation
            if arret.dispositif:
                contenu_total += arret.dispositif
            
            # Supprimer les balises HTML pour le calcul
            contenu_text = re.sub(r'<[^>]+>', '', contenu_total)
            arret.nb_pages = max(1, len(contenu_text) // 2500)

    @api.depends('motivation', 'dispositif', 'expose_faits', 'moyens_parties')
    def _compute_taille_contenu(self):
        """Calcule la taille du contenu en caractères"""
        for arret in self:
            contenu_total = ''
            if arret.expose_faits:
                contenu_total += arret.expose_faits
            if arret.moyens_parties:
                contenu_total += arret.moyens_parties
            if arret.motivation:
                contenu_total += arret.motivation
            if arret.dispositif:
                contenu_total += arret.dispositif
            
            # Supprimer les balises HTML pour le calcul
            contenu_text = re.sub(r'<[^>]+>', '', contenu_total)
            arret.taille_contenu = len(contenu_text)

    @api.depends('date_redaction')
    def _compute_delai_redaction(self):
        """Calcule le délai de rédaction"""
        for arret in self:
            if arret.date_redaction:
                delta = fields.Datetime.now() - arret.date_redaction
                arret.delai_redaction = delta.days
            else:
                arret.delai_redaction = 0

    @api.model
    def create(self, vals):
        """Override pour générer le numéro et chiffrer les données sensibles"""
        if vals.get('numero', _('Nouveau')) == _('Nouveau'):
            vals['numero'] = self._generate_numero(vals.get('chambre'))
        
        # Chiffrer les données sensibles
        sensitive_fields = ['expose_faits', 'moyens_parties', 'motivation', 'dispositif']
        for field in sensitive_fields:
            if field in vals and vals[field]:
                vals[f'{field}_encrypted'] = self.encrypt_field(vals[field])
        
        arret = super().create(vals)
        
        # Créer une action dans le dossier
        if arret.dossier_id:
            arret.dossier_id._create_action(
                'redaction_arret',
                f"Début de rédaction de l'arrêt {arret.numero}"
            )
        
        # Log d'audit
        self.env['cour.supreme.audit.log'].log_judicial_action(
            f"Création de l'arrêt {arret.numero}",
            'cour.supreme.arret',
            arret.id,
            arret.numero,
            f"Arrêt créé pour le dossier {arret.dossier_id.numero}"
        )
        
        return arret

    def write(self, vals):
        """Override pour chiffrer les données sensibles et tracer les modifications"""
        # Chiffrer les champs sensibles
        sensitive_fields = ['expose_faits', 'moyens_parties', 'motivation', 'dispositif']
        for field in sensitive_fields:
            if field in vals and vals[field]:
                vals[f'{field}_encrypted'] = self.encrypt_field(vals[field])
        
        # Incrémenter la version si le contenu change
        content_fields = ['expose_faits', 'moyens_parties', 'motivation', 'dispositif']
        if any(field in vals for field in content_fields):
            for record in self:
                if record.statut not in ['brouillon', 'en_redaction']:
                    vals['version'] = record.version + 1
        
        result = super().write(vals)
        
        # Créer des actions pour les changements importants
        for record in self:
            if 'statut' in vals:
                record.dossier_id._create_action(
                    'changement_statut_arret',
                    f"Arrêt {record.numero}: statut changé vers {vals['statut']}"
                )
        
        return result

    def _generate_numero(self, chambre):
        """Génère un numéro d'arrêt selon la chambre"""
        sequence_codes = {
            'civile': 'cour.supreme.arret.civil',
            'penale': 'cour.supreme.arret.penal',
            'administrative': 'cour.supreme.arret.administratif',
            'constitutionnelle': 'cour.supreme.arret.constitutionnel',
            'electorale': 'cour.supreme.arret.electoral',
        }
        
        sequence_code = sequence_codes.get(chambre, 'cour.supreme.arret.civil')
        return self.env['ir.sequence'].next_by_code(sequence_code) or _('Nouveau')

    @api.constrains('dossier_id', 'deliberation_id')
    def _check_coherence_dossier_deliberation(self):
        """Vérifie la cohérence entre dossier et délibération"""
        for arret in self:
            if arret.deliberation_id and arret.deliberation_id.dossier_id != arret.dossier_id:
                raise ValidationError(
                    _("La délibération doit correspondre au dossier de l'arrêt")
                )

    @api.constrains('date_arret', 'date_redaction')
    def _check_dates_coherence(self):
        """Vérifie la cohérence des dates"""
        for arret in self:
            if arret.date_arret and arret.date_redaction:
                if arret.date_arret < arret.date_redaction.date():
                    raise ValidationError(
                        _("La date d'arrêt ne peut pas être antérieure à la date de rédaction")
                    )

    def action_commencer_redaction(self):
        """Action de début de rédaction"""
        for arret in self:
            if arret.statut != 'brouillon':
                raise UserError(_("Seuls les brouillons peuvent passer en rédaction"))
            
            arret.write({
                'statut': 'en_redaction',
                'date_redaction': fields.Datetime.now(),
            })

    def action_demander_revision(self):
        """Action de demande de révision"""
        for arret in self:
            if arret.statut != 'en_redaction':
                raise UserError(_("Seuls les arrêts en rédaction peuvent être soumis à révision"))
            
            if not arret.motivation or not arret.dispositif:
                raise UserError(_("La motivation et le dispositif sont obligatoires"))
            
            arret.write({'statut': 'en_revision'})

    def action_valider_revision(self):
        """Action de validation de la révision"""
        for arret in self:
            if arret.statut != 'en_revision':
                raise UserError(_("Seuls les arrêts en révision peuvent être validés"))
            
            # Vérifier les permissions
            if not self.env.user.has_group('cour_supreme_base.group_president_chambre'):
                raise AccessError(_("Seuls les présidents de chambre peuvent valider la révision"))
            
            arret.write({'statut': 'pret_signature'})

    def action_retourner_redaction(self):
        """Action de retour en rédaction"""
        for arret in self:
            if arret.statut != 'en_revision':
                raise UserError(_("Seuls les arrêts en révision peuvent retourner en rédaction"))
            
            arret.write({'statut': 'en_redaction'})

    def action_ouvrir_signature(self):
        """Action d'ouverture du processus de signature"""
        return {
            'type': 'ir.actions.act_window',
            'name': _('Signature de l\'arrêt'),
            'res_model': 'cour.supreme.arret.signature.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_arret_id': self.id},
        }

    def action_publier(self):
        """Action de publication de l'arrêt"""
        return {
            'type': 'ir.actions.act_window',
            'name': _('Publication de l\'arrêt'),
            'res_model': 'cour.supreme.arret.publication.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_arret_ids': [(6, 0, self.ids)]},
        }

    def action_notifier_parties(self):
        """Action de notification aux parties"""
        for arret in self:
            if arret.statut != 'publie':
                raise UserError(_("Seuls les arrêts publiés peuvent être notifiés"))
            
            # Créer les notifications pour les parties
            for partie in arret.dossier_id.partie_ids:
                self.env['cour.supreme.dossier.notification'].create_automatic_notification(
                    dossier_id=arret.dossier_id.id,
                    type_notification='arret_rendu',
                    objet=f"Arrêt rendu - {arret.numero}",
                    message=f"L'arrêt {arret.numero} a été rendu dans l'affaire {arret.dossier_id.numero}.",
                    priorite='haute',
                    destinataire_ids=[(6, 0, [partie.contact_id.id])] if partie.contact_id else [],
                    auto_send=True
                )
            
            arret.write({
                'statut': 'notifie',
                'date_notification': fields.Date.today(),
            })

    def action_archiver(self):
        """Action d'archivage de l'arrêt"""
        for arret in self:
            if arret.statut != 'notifie':
                raise UserError(_("Seuls les arrêts notifiés peuvent être archivés"))
            
            arret.write({'statut': 'archive'})

    def action_generer_pdf(self):
        """Action de génération du PDF de l'arrêt"""
        self.ensure_one()
        
        return {
            'type': 'ir.actions.report',
            'report_name': 'cour_supreme_arrets.report_arret_pdf',
            'report_type': 'qweb-pdf',
            'res_ids': self.ids,
            'context': self.env.context,
        }

    def action_anonymiser(self):
        """Action d'anonymisation de l'arrêt pour publication"""
        return {
            'type': 'ir.actions.act_window',
            'name': _('Anonymisation de l\'arrêt'),
            'res_model': 'cour.supreme.arret.anonymisation.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_arret_id': self.id},
        }

    def _get_decrypted_field(self, field_name):
        """Récupère un champ déchiffré"""
        self.ensure_one()
        encrypted_field = f"{field_name}_encrypted"
        if hasattr(self, encrypted_field) and getattr(self, encrypted_field):
            return self.decrypt_field(getattr(self, encrypted_field))
        return getattr(self, field_name, '')

    @api.model
    def get_arrets_en_cours_redaction(self):
        """Retourne les arrêts en cours de rédaction"""
        return self.search([('statut', 'in', ['brouillon', 'en_redaction', 'en_revision'])])

    @api.model
    def get_statistiques_arrets(self, date_debut=None, date_fin=None):
        """Retourne les statistiques des arrêts"""
        domain = []
        if date_debut:
            domain.append(('date_arret', '>=', date_debut))
        if date_fin:
            domain.append(('date_arret', '<=', date_fin))
        
        total = self.search_count(domain)
        publies = self.search_count(domain + [('statut', '=', 'publie')])
        en_cours = self.search_count(domain + [('statut', 'in', ['brouillon', 'en_redaction', 'en_revision'])])
        
        return {
            'total': total,
            'publies': publies,
            'en_cours': en_cours,
            'taux_publication': (publies / total * 100) if total > 0 else 0,
        }

    def name_get(self):
        """Affichage personnalisé du nom"""
        result = []
        for arret in self:
            name = f"{arret.numero}"
            if arret.titre:
                name += f" - {arret.titre[:50]}{'...' if len(arret.titre) > 50 else ''}"
            result.append((arret.id, name))
        return result

    @api.model
    def _name_search(self, name='', args=None, operator='ilike', limit=100, name_get_uid=None):
        """Recherche personnalisée par numéro et titre"""
        args = args or []
        if name:
            args = ['|', ('numero', operator, name), ('titre', operator, name)] + args
        return self._search(args, limit=limit, access_rights_uid=name_get_uid)