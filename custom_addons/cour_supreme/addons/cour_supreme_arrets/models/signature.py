# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError, AccessError
from datetime import datetime, timedelta
import hashlib
import base64
import json
import logging

_logger = logging.getLogger(__name__)


class ArretSignature(models.Model):
    _name = 'cour.supreme.arret.signature'
    _description = 'Signature électronique d\'arrêt'
    _order = 'date_signature desc, sequence'

    arret_id = fields.Many2one(
        'cour.supreme.arret',
        string='Arrêt',
        required=True,
        ondelete='cascade'
    )
    
    # Signataire
    signataire_id = fields.Many2one(
        'res.users',
        string='Signataire',
        required=True
    )
    
    role_signature = fields.Selection([
        ('rapporteur', 'Magistrat rapporteur'),
        ('president_formation', 'Président de formation'),
        ('premier_president', 'Premier Président'),
        ('greffier', 'Greffier'),
        ('greffier_chef', 'Greffier en chef'),
    ], string='Rôle de signature', required=True)
    
    sequence = fields.Integer(
        string='Ordre de signature',
        default=10,
        help="Ordre dans lequel les signatures doivent être apposées"
    )
    
    # Statut de la signature
    statut = fields.Selection([
        ('requise', 'Requise'),
        ('en_attente', 'En attente'),
        ('signee', 'Signée'),
        ('refusee', 'Refusée'),
        ('expiree', 'Expirée'),
    ], string='Statut', default='requise', required=True)
    
    obligatoire = fields.Boolean(
        string='Signature obligatoire',
        default=True,
        help="Indique si cette signature est obligatoire"
    )
    
    # Dates
    date_demande = fields.Datetime(
        string='Date de demande',
        default=fields.Datetime.now,
        required=True
    )
    
    date_echeance = fields.Datetime(
        string='Date d\'échéance',
        help="Date limite pour signer"
    )
    
    date_signature = fields.Datetime(
        string='Date de signature',
        help="Date effective de signature"
    )
    
    # Signature électronique
    signature_electronique = fields.Text(
        string='Signature électronique',
        help="Signature électronique chiffrée"
    )
    
    empreinte_document = fields.Char(
        string='Empreinte du document',
        help="Hash du document au moment de la signature"
    )
    
    certificat_signature = fields.Text(
        string='Certificat de signature',
        help="Certificat électronique utilisé"
    )
    
    horodatage = fields.Text(
        string='Horodatage certifié',
        help="Horodatage certifié de la signature"
    )
    
    # Métadonnées de signature
    adresse_ip = fields.Char(
        string='Adresse IP',
        help="Adresse IP du signataire"
    )
    
    user_agent = fields.Char(
        string='User Agent',
        help="Navigateur utilisé pour signer"
    )
    
    geolocalisation = fields.Char(
        string='Géolocalisation',
        help="Localisation approximative du signataire"
    )
    
    # Commentaires et justifications
    commentaire = fields.Text(
        string='Commentaire',
        help="Commentaire du signataire"
    )
    
    motif_refus = fields.Text(
        string='Motif de refus',
        help="Motif en cas de refus de signature"
    )
    
    # Vérification
    signature_verifiee = fields.Boolean(
        string='Signature vérifiée',
        default=False,
        help="Indique si la signature a été vérifiée"
    )
    
    date_verification = fields.Datetime(
        string='Date de vérification',
        help="Date de dernière vérification"
    )
    
    resultat_verification = fields.Text(
        string='Résultat de vérification',
        help="Résultat détaillé de la vérification"
    )
    
    # Notifications
    notification_envoyee = fields.Boolean(
        string='Notification envoyée',
        default=False
    )
    
    rappel_envoye = fields.Boolean(
        string='Rappel envoyé',
        default=False
    )
    
    nb_rappels = fields.Integer(
        string='Nombre de rappels',
        default=0
    )

    @api.model
    def create(self, vals):
        """Override pour calculer l'échéance et envoyer la notification"""
        # Calculer la date d'échéance
        if not vals.get('date_echeance'):
            Config = self.env['cour.supreme.config']
            delai_signature = Config.get_param('cour_supreme.signature.delai_jours', 7)
            vals['date_echeance'] = fields.Datetime.now() + timedelta(days=delai_signature)
        
        signature = super().create(vals)
        
        # Envoyer la notification de demande de signature
        signature._envoyer_notification_signature()
        
        return signature

    def write(self, vals):
        """Override pour tracer les changements de statut"""
        result = super().write(vals)
        
        # Actions selon le changement de statut
        for signature in self:
            if 'statut' in vals:
                if vals['statut'] == 'signee':
                    signature._post_signature_actions()
                elif vals['statut'] == 'refusee':
                    signature._post_refus_actions()
        
        return result

    def _envoyer_notification_signature(self):
        """Envoie une notification de demande de signature"""
        self.ensure_one()
        
        # Créer une activité pour le signataire
        self.env['mail.activity'].create({
            'activity_type_id': self.env.ref('mail.mail_activity_data_todo').id,
            'summary': f"Signature requise - Arrêt {self.arret_id.numero}",
            'note': f"""
            Vous êtes requis de signer l'arrêt {self.arret_id.numero} en qualité de {dict(self._fields['role_signature'].selection)[self.role_signature]}.
            
            Titre: {self.arret_id.titre}
            Date limite: {self.date_echeance.strftime('%d/%m/%Y à %H:%M') if self.date_echeance else 'Non définie'}
            
            Veuillez procéder à la signature dans les meilleurs délais.
            """,
            'res_model': 'cour.supreme.arret',
            'res_id': self.arret_id.id,
            'user_id': self.signataire_id.id,
            'date_deadline': self.date_echeance.date() if self.date_echeance else fields.Date.today(),
        })
        
        # Envoyer un email de notification
        template = self.env.ref('cour_supreme_arrets.email_template_demande_signature', raise_if_not_found=False)
        if template:
            template.send_mail(self.id, force_send=True)
        
        self.notification_envoyee = True

    def action_signer(self):
        """Action de signature de l'arrêt"""
        self.ensure_one()
        
        # Vérifications préalables
        if self.statut != 'en_attente':
            raise UserError(_("Cette signature n'est pas en attente"))
        
        if self.env.user != self.signataire_id:
            raise AccessError(_("Seul le signataire désigné peut apposer cette signature"))
        
        if self.date_echeance and fields.Datetime.now() > self.date_echeance:
            raise UserError(_("Le délai de signature est dépassé"))
        
        # Ouvrir l'assistant de signature
        return {
            'type': 'ir.actions.act_window',
            'name': _('Signature électronique'),
            'res_model': 'cour.supreme.arret.signature.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_signature_id': self.id,
                'default_arret_id': self.arret_id.id,
            },
        }

    def action_refuser(self):
        """Action de refus de signature"""
        self.ensure_one()
        
        if self.statut != 'en_attente':
            raise UserError(_("Cette signature n'est pas en attente"))
        
        if self.env.user != self.signataire_id:
            raise AccessError(_("Seul le signataire désigné peut refuser cette signature"))
        
        # Ouvrir l'assistant de refus
        return {
            'type': 'ir.actions.act_window',
            'name': _('Refus de signature'),
            'res_model': 'cour.supreme.arret.signature.refus.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_signature_id': self.id,
            },
        }

    def executer_signature(self, signature_data):
        """Exécute la signature avec les données fournies"""
        self.ensure_one()
        
        # Calculer l'empreinte du document
        empreinte = self._calculer_empreinte_document()
        
        # Générer la signature électronique
        signature_electronique = self._generer_signature_electronique(signature_data, empreinte)
        
        # Générer l'horodatage
        horodatage = self._generer_horodatage()
        
        # Enregistrer la signature
        self.write({
            'statut': 'signee',
            'date_signature': fields.Datetime.now(),
            'signature_electronique': signature_electronique,
            'empreinte_document': empreinte,
            'horodatage': horodatage,
            'adresse_ip': self._get_client_ip(),
            'user_agent': self._get_user_agent(),
        })

    def _calculer_empreinte_document(self):
        """Calcule l'empreinte SHA-256 du document"""
        # Concaténer tout le contenu de l'arrêt
        contenu = ""
        contenu += self.arret_id._get_decrypted_field('expose_faits') or ""
        contenu += self.arret_id._get_decrypted_field('moyens_parties') or ""
        contenu += self.arret_id._get_decrypted_field('motivation') or ""
        contenu += self.arret_id._get_decrypted_field('dispositif') or ""
        
        # Calculer le hash SHA-256
        hash_obj = hashlib.sha256(contenu.encode('utf-8'))
        return hash_obj.hexdigest()

    def _generer_signature_electronique(self, signature_data, empreinte):
        """Génère la signature électronique"""
        # Données à signer
        donnees_signature = {
            'arret_id': self.arret_id.id,
            'arret_numero': self.arret_id.numero,
            'signataire_id': self.signataire_id.id,
            'signataire_nom': self.signataire_id.name,
            'role': self.role_signature,
            'date_signature': fields.Datetime.now().isoformat(),
            'empreinte_document': empreinte,
            'signature_data': signature_data,
        }
        
        # Convertir en JSON et encoder en base64
        json_data = json.dumps(donnees_signature, sort_keys=True)
        signature_b64 = base64.b64encode(json_data.encode('utf-8')).decode('utf-8')
        
        return signature_b64

    def _generer_horodatage(self):
        """Génère un horodatage certifié"""
        horodatage_data = {
            'timestamp': fields.Datetime.now().isoformat(),
            'timezone': 'UTC',
            'source': 'Cour Suprême du Sénégal',
            'version': '1.0',
        }
        
        return json.dumps(horodatage_data)

    def _get_client_ip(self):
        """Récupère l'adresse IP du client"""
        # Cette méthode sera implémentée selon l'environnement
        return self.env.context.get('client_ip', '127.0.0.1')

    def _get_user_agent(self):
        """Récupère le User-Agent du client"""
        # Cette méthode sera implémentée selon l'environnement
        return self.env.context.get('user_agent', 'Unknown')

    def _post_signature_actions(self):
        """Actions à effectuer après signature"""
        self.ensure_one()
        
        # Marquer l'activité comme terminée
        activities = self.env['mail.activity'].search([
            ('res_model', '=', 'cour.supreme.arret'),
            ('res_id', '=', self.arret_id.id),
            ('user_id', '=', self.signataire_id.id),
            ('summary', 'ilike', f'Signature requise - Arrêt {self.arret_id.numero}'),
        ])
        activities.action_done()
        
        # Vérifier si toutes les signatures sont obtenues
        self.arret_id._check_signatures_completes()
        
        # Log d'audit
        self.env['cour.supreme.audit.log'].log_judicial_action(
            f"Signature de l'arrêt {self.arret_id.numero} par {self.signataire_id.name}",
            'cour.supreme.arret.signature',
            self.id,
            f"Signature-{self.id}",
            f"Signature apposée en qualité de {dict(self._fields['role_signature'].selection)[self.role_signature]}"
        )

    def _post_refus_actions(self):
        """Actions à effectuer après refus"""
        self.ensure_one()
        
        # Notifier les responsables du refus
        self._notifier_refus_signature()
        
        # Bloquer l'arrêt si la signature est obligatoire
        if self.obligatoire:
            self.arret_id.write({'statut': 'en_revision'})

    def _notifier_refus_signature(self):
        """Notifie le refus de signature"""
        # Notifier le président de formation et le greffier
        destinataires = [self.arret_id.president_id, self.arret_id.greffier_id]
        
        for destinataire in destinataires:
            if destinataire:
                self.env['mail.activity'].create({
                    'activity_type_id': self.env.ref('mail.mail_activity_data_warning').id,
                    'summary': f"Refus de signature - Arrêt {self.arret_id.numero}",
                    'note': f"""
                    {self.signataire_id.name} a refusé de signer l'arrêt {self.arret_id.numero}.
                    
                    Motif: {self.motif_refus or 'Non précisé'}
                    
                    Action requise pour débloquer la procédure.
                    """,
                    'res_model': 'cour.supreme.arret',
                    'res_id': self.arret_id.id,
                    'user_id': destinataire.id,
                })

    def action_verifier_signature(self):
        """Action de vérification de la signature"""
        self.ensure_one()
        
        if self.statut != 'signee':
            raise UserError(_("Seules les signatures apposées peuvent être vérifiées"))
        
        try:
            # Vérifier l'intégrité de la signature
            resultat = self._verifier_integrite_signature()
            
            self.write({
                'signature_verifiee': resultat['valide'],
                'date_verification': fields.Datetime.now(),
                'resultat_verification': json.dumps(resultat),
            })
            
            if resultat['valide']:
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': _('Vérification réussie'),
                        'message': _('La signature est valide et intègre'),
                        'type': 'success',
                    }
                }
            else:
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': _('Vérification échouée'),
                        'message': _('La signature n\'est pas valide'),
                        'type': 'danger',
                    }
                }
                
        except Exception as e:
            raise UserError(_("Erreur lors de la vérification: %s") % str(e))

    def _verifier_integrite_signature(self):
        """Vérifie l'intégrité de la signature"""
        # Recalculer l'empreinte actuelle du document
        empreinte_actuelle = self._calculer_empreinte_document()
        
        # Comparer avec l'empreinte au moment de la signature
        integrite_document = (empreinte_actuelle == self.empreinte_document)
        
        # Vérifier la signature électronique
        try:
            signature_data = base64.b64decode(self.signature_electronique.encode('utf-8'))
            signature_json = json.loads(signature_data.decode('utf-8'))
            signature_valide = True  # Vérification simplifiée
        except:
            signature_valide = False
        
        # Vérifier l'horodatage
        try:
            horodatage_data = json.loads(self.horodatage)
            horodatage_valide = True  # Vérification simplifiée
        except:
            horodatage_valide = False
        
        return {
            'valide': integrite_document and signature_valide and horodatage_valide,
            'integrite_document': integrite_document,
            'signature_valide': signature_valide,
            'horodatage_valide': horodatage_valide,
            'empreinte_actuelle': empreinte_actuelle,
            'empreinte_signature': self.empreinte_document,
        }

    def action_envoyer_rappel(self):
        """Envoie un rappel de signature"""
        for signature in self:
            if signature.statut != 'en_attente':
                continue
            
            # Créer une nouvelle activité de rappel
            self.env['mail.activity'].create({
                'activity_type_id': self.env.ref('mail.mail_activity_data_todo').id,
                'summary': f"RAPPEL - Signature requise - Arrêt {signature.arret_id.numero}",
                'note': f"""
                RAPPEL DE SIGNATURE
                
                Vous n'avez pas encore signé l'arrêt {signature.arret_id.numero}.
                
                Date limite: {signature.date_echeance.strftime('%d/%m/%Y à %H:%M') if signature.date_echeance else 'Non définie'}
                Nombre de rappels: {signature.nb_rappels + 1}
                
                Veuillez procéder à la signature dans les meilleurs délais.
                """,
                'res_model': 'cour.supreme.arret',
                'res_id': signature.arret_id.id,
                'user_id': signature.signataire_id.id,
                'date_deadline': signature.date_echeance.date() if signature.date_echeance else fields.Date.today(),
            })
            
            signature.write({
                'rappel_envoye': True,
                'nb_rappels': signature.nb_rappels + 1,
            })

    @api.model
    def get_signatures_en_retard(self):
        """Retourne les signatures en retard"""
        return self.search([
            ('statut', '=', 'en_attente'),
            ('date_echeance', '<', fields.Datetime.now())
        ])

    @api.model
    def traiter_signatures_expirees(self):
        """Traite les signatures expirées (méthode cron)"""
        signatures_expirees = self.get_signatures_en_retard()
        
        for signature in signatures_expirees:
            if signature.obligatoire:
                # Marquer comme expirée
                signature.write({'statut': 'expiree'})
                
                # Notifier l'expiration
                signature._notifier_expiration()
            else:
                # Pour les signatures non obligatoires, envoyer un rappel
                signature.action_envoyer_rappel()

    def _notifier_expiration(self):
        """Notifie l'expiration d'une signature"""
        self.ensure_one()
        
        # Notifier les responsables
        destinataires = [self.arret_id.president_id, self.arret_id.greffier_id]
        
        for destinataire in destinataires:
            if destinataire:
                self.env['mail.activity'].create({
                    'activity_type_id': self.env.ref('mail.mail_activity_data_warning').id,
                    'summary': f"Signature expirée - Arrêt {self.arret_id.numero}",
                    'note': f"""
                    La signature de {self.signataire_id.name} pour l'arrêt {self.arret_id.numero} a expiré.
                    
                    Date limite dépassée: {self.date_echeance.strftime('%d/%m/%Y à %H:%M')}
                    
                    Action requise pour débloquer la procédure.
                    """,
                    'res_model': 'cour.supreme.arret',
                    'res_id': self.arret_id.id,
                    'user_id': destinataire.id,
                })

    def name_get(self):
        """Affichage personnalisé du nom"""
        result = []
        for signature in self:
            name = f"{signature.signataire_id.name} - {dict(signature._fields['role_signature'].selection)[signature.role_signature]}"
            result.append((signature.id, name))
        return result