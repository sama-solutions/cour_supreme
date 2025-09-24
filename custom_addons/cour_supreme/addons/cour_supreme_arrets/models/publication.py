# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError
from datetime import datetime, timedelta
import logging

_logger = logging.getLogger(__name__)


class ArretPublication(models.Model):
    _name = 'cour.supreme.arret.publication'
    _description = 'Publication d\'arrêt'
    _order = 'date_publication desc, id desc'

    arret_id = fields.Many2one(
        'cour.supreme.arret',
        string='Arrêt',
        required=True,
        ondelete='cascade'
    )
    
    # Type de publication
    type_publication = fields.Selection([
        ('bulletin_officiel', 'Bulletin officiel'),
        ('site_web', 'Site web'),
        ('base_jurisprudence', 'Base jurisprudentielle'),
        ('notification_parties', 'Notification aux parties'),
        ('diffusion_presse', 'Diffusion presse'),
        ('archive_nationale', 'Archives nationales'),
    ], string='Type de publication', required=True)
    
    # Statut de la publication
    statut = fields.Selection([
        ('programmee', 'Programmée'),
        ('en_cours', 'En cours'),
        'publiee', 'Publiée'),
        ('echec', 'Échec'),
        ('annulee', 'Annulée'),
    ], string='Statut', default='programmee', required=True)
    
    # Dates
    date_programmation = fields.Datetime(
        string='Date de programmation',
        default=fields.Datetime.now,
        required=True
    )
    
    date_publication = fields.Datetime(
        string='Date de publication',
        help="Date effective de publication"
    )
    
    date_echeance = fields.Datetime(
        string='Date d\'échéance',
        help="Date limite de publication"
    )
    
    # Configuration de publication
    anonymise = fields.Boolean(
        string='Anonymisé',
        default=False,
        help="Indique si l'arrêt doit être anonymisé pour cette publication"
    )
    
    format_publication = fields.Selection([
        ('pdf', 'PDF'),
        ('html', 'HTML'),
        ('docx', 'Word'),
        ('txt', 'Texte'),
        ('xml', 'XML'),
    ], string='Format', default='pdf')
    
    # Contenu publié
    contenu_publie = fields.Html(
        string='Contenu publié',
        help="Contenu effectivement publié (peut être différent de l'original si anonymisé)"
    )
    
    url_publication = fields.Char(
        string='URL de publication',
        help="URL où l'arrêt a été publié"
    )
    
    # Métadonnées
    reference_publication = fields.Char(
        string='Référence de publication',
        help="Référence unique de cette publication"
    )
    
    numero_bulletin = fields.Char(
        string='Numéro de bulletin',
        help="Numéro du bulletin officiel"
    )
    
    page_debut = fields.Integer(
        string='Page de début',
        help="Page de début dans le bulletin"
    )
    
    page_fin = fields.Integer(
        string='Page de fin',
        help="Page de fin dans le bulletin"
    )
    
    # Diffusion
    nb_consultations = fields.Integer(
        string='Nombre de consultations',
        default=0,
        help="Nombre de fois que cette publication a été consultée"
    )
    
    derniere_consultation = fields.Datetime(
        string='Dernière consultation',
        help="Date de dernière consultation"
    )
    
    # Notifications
    notification_ids = fields.One2many(
        'cour.supreme.arret.publication.notification',
        'publication_id',
        string='Notifications'
    )
    
    # Erreurs et logs
    message_erreur = fields.Text(
        string='Message d\'erreur',
        help="Message d'erreur en cas d'échec de publication"
    )
    
    log_publication = fields.Text(
        string='Log de publication',
        help="Log détaillé du processus de publication"
    )
    
    # Métadonnées
    user_id = fields.Many2one(
        'res.users',
        string='Publié par',
        default=lambda self: self.env.user
    )
    
    active = fields.Boolean(
        string='Actif',
        default=True
    )

    @api.model
    def create(self, vals):
        """Override pour générer la référence de publication"""
        if not vals.get('reference_publication'):
            vals['reference_publication'] = self._generate_reference_publication(vals)
        
        publication = super().create(vals)
        
        # Programmer la publication si nécessaire
        if publication.statut == 'programmee':
            publication._programmer_publication()
        
        return publication

    def _generate_reference_publication(self, vals):
        """Génère une référence unique de publication"""
        arret = self.env['cour.supreme.arret'].browse(vals['arret_id'])
        type_pub = vals['type_publication']
        
        sequence_code = f'cour.supreme.publication.{type_pub}'
        sequence = self.env['ir.sequence'].next_by_code(sequence_code)
        
        if not sequence:
            # Générer une référence basique
            sequence = f"{type_pub.upper()}-{arret.numero}-{fields.Date.today().strftime('%Y%m%d')}"
        
        return sequence

    def _programmer_publication(self):
        """Programme la publication selon le type"""
        self.ensure_one()
        
        Config = self.env['cour.supreme.config']
        
        # Calculer la date d'échéance selon le type
        delai_jours = 0
        if self.type_publication == 'bulletin_officiel':
            delai_jours = Config.get_param('cour_supreme.publication.delai_bulletin', 30)
        elif self.type_publication == 'site_web':
            delai_jours = Config.get_param('cour_supreme.publication.delai_web', 7)
        elif self.type_publication == 'notification_parties':
            delai_jours = Config.get_param('cour_supreme.publication.delai_notification', 15)
        else:
            delai_jours = Config.get_param('cour_supreme.publication.delai_defaut', 15)
        
        if delai_jours > 0:
            self.date_echeance = fields.Datetime.now() + timedelta(days=delai_jours)
        
        # Programmer la tâche de publication
        self._schedule_publication_task()

    def _schedule_publication_task(self):
        """Programme une tâche de publication"""
        # Cette méthode sera implémentée avec le système de tâches d'Odoo
        pass

    def action_publier_maintenant(self):
        """Action de publication immédiate"""
        for publication in self:
            if publication.statut != 'programmee':
                raise UserError(_("Seules les publications programmées peuvent être publiées"))
            
            try:
                publication._executer_publication()
            except Exception as e:
                publication.write({
                    'statut': 'echec',
                    'message_erreur': str(e),
                })
                raise

    def _executer_publication(self):
        """Exécute la publication selon le type"""
        self.ensure_one()
        
        self.write({'statut': 'en_cours'})
        
        try:
            if self.type_publication == 'bulletin_officiel':
                self._publier_bulletin_officiel()
            elif self.type_publication == 'site_web':
                self._publier_site_web()
            elif self.type_publication == 'base_jurisprudence':
                self._publier_base_jurisprudence()
            elif self.type_publication == 'notification_parties':
                self._publier_notification_parties()
            elif self.type_publication == 'diffusion_presse':
                self._publier_diffusion_presse()
            elif self.type_publication == 'archive_nationale':
                self._publier_archive_nationale()
            
            self.write({
                'statut': 'publiee',
                'date_publication': fields.Datetime.now(),
            })
            
        except Exception as e:
            self.write({
                'statut': 'echec',
                'message_erreur': str(e),
            })
            raise

    def _publier_bulletin_officiel(self):
        """Publie dans le bulletin officiel"""
        # Préparer le contenu pour le bulletin
        contenu = self._preparer_contenu_publication()
        
        # Générer le PDF
        pdf_content = self._generer_pdf_bulletin(contenu)
        
        # Enregistrer dans le système de gestion des bulletins
        bulletin = self._get_bulletin_courant()
        
        # Ajouter l'arrêt au bulletin
        self._ajouter_au_bulletin(bulletin, pdf_content)
        
        self.contenu_publie = contenu
        self.numero_bulletin = bulletin.numero

    def _publier_site_web(self):
        """Publie sur le site web"""
        contenu = self._preparer_contenu_publication()
        
        # Anonymiser si nécessaire
        if self.anonymise:
            contenu = self._anonymiser_contenu(contenu)
        
        # Publier sur le site web
        url = self._publier_sur_site_web(contenu)
        
        self.contenu_publie = contenu
        self.url_publication = url

    def _publier_base_jurisprudence(self):
        """Publie dans la base jurisprudentielle"""
        contenu = self._preparer_contenu_publication()
        
        # Indexer pour la recherche
        self._indexer_pour_recherche(contenu)
        
        # Enregistrer dans la base jurisprudentielle
        self._enregistrer_base_jurisprudence(contenu)
        
        self.contenu_publie = contenu

    def _publier_notification_parties(self):
        """Notifie les parties"""
        # Créer les notifications pour chaque partie
        for partie in self.arret_id.dossier_id.partie_ids:
            notification = self.env['cour.supreme.arret.publication.notification'].create({
                'publication_id': self.id,
                'destinataire_id': partie.contact_id.id if partie.contact_id else False,
                'type_destinataire': 'partie',
                'nom_destinataire': partie.nom,
                'email_destinataire': partie.email,
                'adresse_destinataire': partie.adresse,
            })
            
            # Envoyer la notification
            notification.action_envoyer()

    def _publier_diffusion_presse(self):
        """Diffuse à la presse"""
        # Préparer le communiqué de presse
        communique = self._preparer_communique_presse()
        
        # Envoyer aux contacts presse
        contacts_presse = self._get_contacts_presse()
        
        for contact in contacts_presse:
            self._envoyer_communique_presse(contact, communique)

    def _publier_archive_nationale(self):
        """Archive aux archives nationales"""
        contenu = self._preparer_contenu_publication()
        
        # Préparer le dossier d'archivage
        dossier_archivage = self._preparer_dossier_archivage(contenu)
        
        # Envoyer aux archives nationales
        self._envoyer_archives_nationales(dossier_archivage)

    def _preparer_contenu_publication(self):
        """Prépare le contenu pour publication"""
        arret = self.arret_id
        
        # Construire le contenu complet
        contenu = f"""
        <div class="arret-publication">
            <div class="en-tete">
                <h1>COUR SUPRÊME DU SÉNÉGAL</h1>
                <h2>{dict(arret._fields['chambre'].selection)[arret.chambre].upper()}</h2>
                <h3>Arrêt n° {arret.numero}</h3>
                <p>Du {arret.date_arret.strftime('%d %B %Y') if arret.date_arret else ''}</p>
            </div>
            
            <div class="formation">
                <p><strong>Formation de jugement :</strong> {arret.formation_id.name if arret.formation_id else ''}</p>
                <p><strong>Président :</strong> {arret.president_id.name if arret.president_id else ''}</p>
                <p><strong>Rapporteur :</strong> {arret.rapporteur_id.name if arret.rapporteur_id else ''}</p>
                <p><strong>Greffier :</strong> {arret.greffier_id.name if arret.greffier_id else ''}</p>
            </div>
            
            <div class="parties">
                <h3>PARTIES</h3>
                {self._generer_section_parties()}
            </div>
            
            <div class="contenu">
                {arret._get_decrypted_field('expose_faits') or ''}
                {arret._get_decrypted_field('moyens_parties') or ''}
                {arret._get_decrypted_field('motivation') or ''}
                {arret._get_decrypted_field('dispositif') or ''}
            </div>
            
            <div class="signatures">
                <p>Le Président : {arret.president_id.name if arret.president_id else ''}</p>
                <p>Le Rapporteur : {arret.rapporteur_id.name if arret.rapporteur_id else ''}</p>
                <p>Le Greffier : {arret.greffier_id.name if arret.greffier_id else ''}</p>
            </div>
        </div>
        """
        
        return contenu

    def _generer_section_parties(self):
        """Génère la section des parties"""
        parties_html = ""
        
        for partie in self.arret_id.dossier_id.partie_ids:
            parties_html += f"""
            <p><strong>{dict(partie._fields['type_partie'].selection)[partie.type_partie]} :</strong> 
            {partie.nom}</p>
            """
        
        return parties_html

    def _anonymiser_contenu(self, contenu):
        """Anonymise le contenu pour publication publique"""
        # Remplacer les noms par des initiales
        # Cette fonction sera développée selon les règles d'anonymisation
        contenu_anonymise = contenu
        
        # Anonymiser les noms des parties
        for partie in self.arret_id.dossier_id.partie_ids:
            if partie.nom:
                initiales = self._generer_initiales(partie.nom)
                contenu_anonymise = contenu_anonymise.replace(partie.nom, initiales)
        
        return contenu_anonymise

    def _generer_initiales(self, nom_complet):
        """Génère les initiales d'un nom"""
        mots = nom_complet.split()
        initiales = ""
        
        for i, mot in enumerate(mots):
            if i == 0:
                # Premier mot : première lettre + points
                initiales += mot[0].upper() + "."
            else:
                # Autres mots : première lettre seulement
                initiales += " " + mot[0].upper() + "."
        
        return initiales

    def action_annuler(self):
        """Action d'annulation de la publication"""
        for publication in self:
            if publication.statut == 'publiee':
                raise UserError(_("Une publication déjà effectuée ne peut pas être annulée"))
            
            publication.write({'statut': 'annulee'})

    def action_reprogrammer(self):
        """Action de reprogrammation de la publication"""
        for publication in self:
            if publication.statut not in ['echec', 'annulee']:
                raise UserError(_("Seules les publications en échec ou annulées peuvent être reprogrammées"))
            
            publication.write({
                'statut': 'programmee',
                'message_erreur': False,
                'date_programmation': fields.Datetime.now(),
            })
            
            publication._programmer_publication()

    @api.model
    def get_publications_en_retard(self):
        """Retourne les publications en retard"""
        return self.search([
            ('statut', 'in', ['programmee', 'en_cours']),
            ('date_echeance', '<', fields.Datetime.now())
        ])

    @api.model
    def get_statistiques_publications(self, date_debut=None, date_fin=None):
        """Retourne les statistiques de publication"""
        domain = []
        if date_debut:
            domain.append(('date_publication', '>=', date_debut))
        if date_fin:
            domain.append(('date_publication', '<=', date_fin))
        
        total = self.search_count(domain)
        publiees = self.search_count(domain + [('statut', '=', 'publiee')])
        en_retard = len(self.get_publications_en_retard())
        
        return {
            'total': total,
            'publiees': publiees,
            'en_retard': en_retard,
            'taux_reussite': (publiees / total * 100) if total > 0 else 0,
        }


class ArretPublicationNotification(models.Model):
    _name = 'cour.supreme.arret.publication.notification'
    _description = 'Notification de publication d\'arrêt'

    publication_id = fields.Many2one(
        'cour.supreme.arret.publication',
        string='Publication',
        required=True,
        ondelete='cascade'
    )
    
    # Destinataire
    destinataire_id = fields.Many2one(
        'res.partner',
        string='Destinataire'
    )
    
    type_destinataire = fields.Selection([
        ('partie', 'Partie au procès'),
        ('avocat', 'Avocat'),
        ('presse', 'Presse'),
        ('institution', 'Institution'),
        ('autre', 'Autre'),
    ], string='Type de destinataire', required=True)
    
    nom_destinataire = fields.Char(
        string='Nom du destinataire',
        required=True
    )
    
    email_destinataire = fields.Char(
        string='Email'
    )
    
    adresse_destinataire = fields.Text(
        string='Adresse postale'
    )
    
    # Notification
    mode_notification = fields.Selection([
        ('email', 'Email'),
        ('courrier', 'Courrier postal'),
        ('huissier', 'Huissier'),
        ('publication', 'Publication'),
    ], string='Mode de notification', default='email')
    
    statut_notification = fields.Selection([
        ('programmee', 'Programmée'),
        ('envoyee', 'Envoyée'),
        ('recue', 'Reçue'),
        ('echec', 'Échec'),
    ], string='Statut', default='programmee')
    
    date_envoi = fields.Datetime(
        string='Date d\'envoi'
    )
    
    date_reception = fields.Datetime(
        string='Date de réception'
    )
    
    message_erreur = fields.Text(
        string='Message d\'erreur'
    )

    def action_envoyer(self):
        """Envoie la notification"""
        for notification in self:
            try:
                if notification.mode_notification == 'email':
                    notification._envoyer_email()
                elif notification.mode_notification == 'courrier':
                    notification._envoyer_courrier()
                elif notification.mode_notification == 'huissier':
                    notification._envoyer_huissier()
                elif notification.mode_notification == 'publication':
                    notification._envoyer_publication()
                
                notification.write({
                    'statut_notification': 'envoyee',
                    'date_envoi': fields.Datetime.now(),
                })
                
            except Exception as e:
                notification.write({
                    'statut_notification': 'echec',
                    'message_erreur': str(e),
                })

    def _envoyer_email(self):
        """Envoie la notification par email"""
        if not self.email_destinataire:
            raise UserError(_("Aucune adresse email pour ce destinataire"))
        
        # Préparer l'email
        template = self.env.ref('cour_supreme_arrets.email_template_notification_arret')
        
        template.send_mail(
            self.id,
            force_send=True,
            email_values={
                'email_to': self.email_destinataire,
                'subject': f"Notification d'arrêt - {self.publication_id.arret_id.numero}",
            }
        )

    def _envoyer_courrier(self):
        """Prépare l'envoi par courrier postal"""
        # Générer le courrier de notification
        # Cette méthode sera implémentée selon les besoins
        pass

    def _envoyer_huissier(self):
        """Prépare la notification par huissier"""
        # Préparer les documents pour l'huissier
        # Cette méthode sera implémentée selon les besoins
        pass

    def _envoyer_publication(self):
        """Effectue la notification par publication"""
        # Publier dans les journaux d'annonces légales
        # Cette méthode sera implémentée selon les besoins
        pass