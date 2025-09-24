# Modèle de Données - Module Odoo 18 CE pour la Cour Suprême du Sénégal

## Vue d'ensemble

Le modèle de données est conçu pour supporter l'ensemble des processus judiciaires de la Cour Suprême, de l'enregistrement des pourvois jusqu'à la publication des arrêts, en passant par les délibérations et la gestion des formations.

## Diagramme Entité-Relation

```mermaid
erDiagram
    DOSSIER ||--o{ PARTIE : contient
    DOSSIER ||--o{ PIECE : contient
    DOSSIER ||--|| FORMATION : "attribué à"
    DOSSIER ||--o| DELIBERATION : "fait l'objet de"
    DOSSIER ||--o| ARRET : "aboutit à"
    
    FORMATION ||--o{ MAGISTRAT : "composée de"
    FORMATION ||--o{ DOSSIER : traite
    
    DELIBERATION ||--o{ VOTE : "comprend"
    DELIBERATION ||--|| DOSSIER : concerne
    
    ARRET ||--|| DOSSIER : "statue sur"
    ARRET ||--o{ ARRET_VERSION : "a des versions"
    
    MAGISTRAT ||--o{ VOTE : émet
    MAGISTRAT ||--o{ FORMATION : "membre de"
    
    PARTIE ||--|| DOSSIER : "partie à"
    PARTIE ||--o| AVOCAT : "représentée par"
    
    PIECE ||--|| DOSSIER : "attachée à"
    PIECE ||--o{ PIECE_VERSION : "a des versions"
```

## Modules et Modèles

### 1. Module cour_supreme_base

#### 1.1 Configuration (cour.supreme.config)
```python
class CourSupremeConfig(models.Model):
    _name = 'cour.supreme.config'
    _description = 'Configuration générale de la Cour Suprême'
    _rec_name = 'key'
    
    key = fields.Char('Clé de configuration', required=True, index=True)
    value = fields.Text('Valeur')
    type = fields.Selection([
        ('string', 'Chaîne de caractères'),
        ('integer', 'Entier'),
        ('float', 'Décimal'),
        ('boolean', 'Booléen'),
        ('json', 'JSON'),
        ('date', 'Date'),
        ('datetime', 'Date et heure')
    ], required=True, default='string')
    description = fields.Text('Description')
    module = fields.Char('Module', required=True)
    active = fields.Boolean('Actif', default=True)
    
    _sql_constraints = [
        ('unique_key', 'UNIQUE(key)', 'La clé de configuration doit être unique')
    ]
```

#### 1.2 Spécialités Juridiques (cour.supreme.specialite)
```python
class Specialite(models.Model):
    _name = 'cour.supreme.specialite'
    _description = 'Spécialités juridiques'
    _order = 'name'
    
    name = fields.Char('Nom de la spécialité', required=True)
    code = fields.Char('Code', required=True, size=10)
    description = fields.Text('Description')
    chambre = fields.Selection([
        ('civile', 'Chambre Civile'),
        ('penale', 'Chambre Pénale'),
        ('administrative', 'Chambre Administrative')
    ], required=True)
    active = fields.Boolean('Actif', default=True)
    
    _sql_constraints = [
        ('unique_code', 'UNIQUE(code)', 'Le code de spécialité doit être unique')
    ]
```

#### 1.3 Formations de Jugement (cour.supreme.formation)
```python
class Formation(models.Model):
    _name = 'cour.supreme.formation'
    _description = 'Formation de jugement'
    _order = 'name'
    
    name = fields.Char('Nom de la formation', required=True)
    code = fields.Char('Code', required=True, size=10)
    chambre = fields.Selection([
        ('civile', 'Chambre Civile'),
        ('penale', 'Chambre Pénale'),
        ('administrative', 'Chambre Administrative'),
        ('pleniere', 'Assemblée Plénière')
    ], required=True)
    
    president_id = fields.Many2one('res.users', 'Président de formation',
                                  domain=[('groups_id', 'in', [ref('cour_supreme_base.group_magistrat')])])
    magistrat_ids = fields.Many2many('res.users', 'formation_magistrat_rel',
                                    'formation_id', 'magistrat_id', 'Magistrats',
                                    domain=[('groups_id', 'in', [ref('cour_supreme_base.group_magistrat')])])
    
    specialite_ids = fields.Many2many('cour.supreme.specialite', 'formation_specialite_rel',
                                     'formation_id', 'specialite_id', 'Spécialités')
    
    nb_magistrats_requis = fields.Integer('Nombre de magistrats requis', default=5)
    active = fields.Boolean('Actif', default=True)
    
    # Statistiques
    nb_dossiers_en_cours = fields.Integer('Dossiers en cours', compute='_compute_stats')
    nb_dossiers_total = fields.Integer('Total dossiers', compute='_compute_stats')
    charge_travail = fields.Float('Charge de travail (%)', compute='_compute_stats')
    
    @api.depends('dossier_ids.state')
    def _compute_stats(self):
        for formation in self:
            dossiers = self.env['cour.supreme.dossier'].search([('formation_id', '=', formation.id)])
            formation.nb_dossiers_total = len(dossiers)
            formation.nb_dossiers_en_cours = len(dossiers.filtered(lambda d: d.state not in ['clos', 'archive']))
            formation.charge_travail = (formation.nb_dossiers_en_cours / 100.0) * 100 if formation.nb_dossiers_en_cours else 0
```

#### 1.4 Extension Utilisateur (res.users)
```python
class ResUsers(models.Model):
    _inherit = 'res.users'
    
    # Informations magistrat
    matricule = fields.Char('Matricule', size=20)
    grade = fields.Selection([
        ('conseiller', 'Conseiller'),
        ('president_chambre', 'Président de Chambre'),
        ('premier_president', 'Premier Président'),
        ('procureur_general', 'Procureur Général'),
        ('avocat_general', 'Avocat Général')
    ], string='Grade')
    
    date_nomination = fields.Date('Date de nomination')
    date_installation = fields.Date('Date d\'installation')
    
    specialite_ids = fields.Many2many('cour.supreme.specialite', 'user_specialite_rel',
                                     'user_id', 'specialite_id', 'Spécialités')
    formation_ids = fields.Many2many('cour.supreme.formation', 'formation_magistrat_rel',
                                    'magistrat_id', 'formation_id', 'Formations')
    
    # Statistiques
    nb_dossiers_rapporteur = fields.Integer('Dossiers comme rapporteur', compute='_compute_stats_magistrat')
    nb_deliberations = fields.Integer('Délibérations participées', compute='_compute_stats_magistrat')
    
    @api.depends('dossier_rapporteur_ids', 'vote_ids')
    def _compute_stats_magistrat(self):
        for user in self:
            user.nb_dossiers_rapporteur = len(user.dossier_rapporteur_ids)
            user.nb_deliberations = len(user.vote_ids.mapped('deliberation_id'))
```

### 2. Module cour_supreme_dossiers

#### 2.1 Dossier Principal (cour.supreme.dossier)
```python
class Dossier(models.Model):
    _name = 'cour.supreme.dossier'
    _description = 'Dossier de la Cour Suprême'
    _order = 'date_enregistrement desc'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    
    # Identification
    numero = fields.Char('Numéro de dossier', required=True, readonly=True, 
                        default=lambda self: self._generate_numero())
    numero_rg = fields.Char('Numéro RG', help='Numéro du rôle général')
    
    # Type et nature
    type_pourvoi = fields.Selection([
        ('civil', 'Civil'),
        ('penal', 'Pénal'),
        ('administratif', 'Administratif'),
        ('constitutionnel', 'Constitutionnel'),
        ('electoral', 'Électoral'),
        ('disciplinaire', 'Disciplinaire')
    ], required=True, tracking=True)
    
    nature_affaire = fields.Selection([
        ('cassation', 'Pourvoi en cassation'),
        ('revision', 'Demande de révision'),
        ('renvoi', 'Renvoi après cassation'),
        ('conflit', 'Conflit de juridiction'),
        ('autre', 'Autre')
    ], required=True, default='cassation')
    
    # Parties
    demandeur_ids = fields.One2many('cour.supreme.partie', 'dossier_id',
                                   domain=[('type', '=', 'demandeur')], string='Demandeurs')
    defendeur_ids = fields.One2many('cour.supreme.partie', 'dossier_id',
                                   domain=[('type', '=', 'defendeur')], string='Défendeurs')
    
    # Attribution et traitement
    formation_id = fields.Many2one('cour.supreme.formation', 'Formation de jugement', tracking=True)
    rapporteur_id = fields.Many2one('res.users', 'Magistrat rapporteur',
                                   domain=[('groups_id', 'in', [ref('cour_supreme_base.group_magistrat')])],
                                   tracking=True)
    
    # Dates importantes
    date_enregistrement = fields.Datetime('Date d\'enregistrement', 
                                         default=fields.Datetime.now, required=True)
    date_attribution = fields.Datetime('Date d\'attribution', tracking=True)
    date_limite_instruction = fields.Date('Date limite instruction', compute='_compute_dates_limites')
    date_limite_deliberation = fields.Date('Date limite délibération', compute='_compute_dates_limites')
    date_audience = fields.Datetime('Date d\'audience')
    date_cloture = fields.Datetime('Date de clôture')
    
    # État du dossier
    state = fields.Selection([
        ('enregistre', 'Enregistré'),
        ('attribue', 'Attribué'),
        ('instruction', 'En instruction'),
        ('pret_deliberation', 'Prêt pour délibération'),
        ('deliberation', 'En délibération'),
        ('arret_redaction', 'Arrêt en rédaction'),
        ('arret_rendu', 'Arrêt rendu'),
        ('clos', 'Clos'),
        ('archive', 'Archivé')
    ], default='enregistre', tracking=True)
    
    # Priorité et urgence
    priorite = fields.Selection([
        ('normale', 'Normale'),
        ('urgente', 'Urgente'),
        ('tres_urgente', 'Très urgente')
    ], default='normale', tracking=True)
    
    # Pièces et documents
    piece_ids = fields.One2many('cour.supreme.piece', 'dossier_id', 'Pièces du dossier')
    nb_pieces = fields.Integer('Nombre de pièces', compute='_compute_nb_pieces')
    
    # Relations
    deliberation_id = fields.One2many('cour.supreme.deliberation', 'dossier_id', 'Délibération')
    arret_id = fields.One2many('cour.supreme.arret', 'dossier_id', 'Arrêt')
    
    # Champs calculés
    delai_instruction = fields.Integer('Délai instruction (jours)', compute='_compute_delais')
    delai_total = fields.Integer('Délai total (jours)', compute='_compute_delais')
    en_retard = fields.Boolean('En retard', compute='_compute_retards')
    
    @api.model
    def _generate_numero(self):
        """Génère un numéro de dossier unique"""
        year = fields.Date.today().year
        sequence = self.env['ir.sequence'].next_by_code('cour.supreme.dossier') or '0001'
        return f"CS-{year}-{sequence}"
    
    @api.depends('date_enregistrement', 'type_pourvoi')
    def _compute_dates_limites(self):
        """Calcule les dates limites selon les délais légaux"""
        for dossier in self:
            if dossier.date_enregistrement:
                # Délais selon le type de pourvoi
                delais = {
                    'civil': 365,  # 12 mois
                    'penal': 180,  # 6 mois
                    'administratif': 365,  # 12 mois
                    'constitutionnel': 90,  # 3 mois
                    'electoral': 30,  # 1 mois
                    'disciplinaire': 180  # 6 mois
                }
                delai = delais.get(dossier.type_pourvoi, 365)
                date_base = fields.Date.from_string(dossier.date_enregistrement.date())
                dossier.date_limite_instruction = date_base + timedelta(days=delai-30)
                dossier.date_limite_deliberation = date_base + timedelta(days=delai)
    
    @api.depends('piece_ids')
    def _compute_nb_pieces(self):
        for dossier in self:
            dossier.nb_pieces = len(dossier.piece_ids)
    
    @api.depends('date_enregistrement', 'date_cloture', 'date_attribution')
    def _compute_delais(self):
        for dossier in self:
            if dossier.date_enregistrement:
                date_fin = dossier.date_cloture or fields.Datetime.now()
                dossier.delai_total = (date_fin.date() - dossier.date_enregistrement.date()).days
                
                if dossier.date_attribution:
                    dossier.delai_instruction = (date_fin.date() - dossier.date_attribution.date()).days
                else:
                    dossier.delai_instruction = 0
    
    @api.depends('date_limite_deliberation', 'state')
    def _compute_retards(self):
        today = fields.Date.today()
        for dossier in self:
            dossier.en_retard = (dossier.date_limite_deliberation and 
                               dossier.date_limite_deliberation < today and 
                               dossier.state not in ['arret_rendu', 'clos', 'archive'])
```

#### 2.2 Parties au Procès (cour.supreme.partie)
```python
class Partie(models.Model):
    _name = 'cour.supreme.partie'
    _description = 'Partie au procès'
    _rec_name = 'nom_complet'
    
    dossier_id = fields.Many2one('cour.supreme.dossier', 'Dossier', required=True, ondelete='cascade')
    
    type = fields.Selection([
        ('demandeur', 'Demandeur'),
        ('defendeur', 'Défendeur'),
        ('intervenant', 'Intervenant')
    ], required=True)
    
    # Personne physique
    nom = fields.Char('Nom', required=True)
    prenom = fields.Char('Prénom')
    nom_complet = fields.Char('Nom complet', compute='_compute_nom_complet', store=True)
    
    # Personne morale
    est_personne_morale = fields.Boolean('Personne morale')
    raison_sociale = fields.Char('Raison sociale')
    forme_juridique = fields.Char('Forme juridique')
    
    # Informations complémentaires
    qualite = fields.Char('Qualité')
    profession = fields.Char('Profession')
    adresse = fields.Text('Adresse')
    telephone = fields.Char('Téléphone')
    email = fields.Char('Email')
    
    # Représentation
    avocat_id = fields.Many2one('res.partner', 'Avocat', 
                               domain=[('is_company', '=', False), ('category_id.name', 'ilike', 'Avocat')])
    cabinet_avocat = fields.Char('Cabinet d\'avocat')
    
    @api.depends('nom', 'prenom', 'raison_sociale', 'est_personne_morale')
    def _compute_nom_complet(self):
        for partie in self:
            if partie.est_personne_morale:
                partie.nom_complet = partie.raison_sociale or partie.nom
            else:
                partie.nom_complet = f"{partie.nom} {partie.prenom or ''}".strip()
```

#### 2.3 Pièces du Dossier (cour.supreme.piece)
```python
class Piece(models.Model):
    _name = 'cour.supreme.piece'
    _description = 'Pièce du dossier'
    _order = 'numero_ordre, date_creation desc'
    _inherit = ['mail.thread']
    
    dossier_id = fields.Many2one('cour.supreme.dossier', 'Dossier', required=True, ondelete='cascade')
    
    # Identification
    numero_ordre = fields.Integer('Numéro d\'ordre', required=True)
    nom = fields.Char('Nom de la pièce', required=True)
    description = fields.Text('Description')
    
    # Type et catégorie
    type_piece = fields.Selection([
        ('memoire', 'Mémoire'),
        ('jugement', 'Jugement attaqué'),
        ('arret', 'Arrêt attaqué'),
        ('piece_procedure', 'Pièce de procédure'),
        ('piece_fond', 'Pièce de fond'),
        ('correspondance', 'Correspondance'),
        ('autre', 'Autre')
    ], required=True)
    
    categorie = fields.Selection([
        ('originale', 'Pièce originale'),
        ('copie', 'Copie'),
        ('extrait', 'Extrait'),
        ('traduction', 'Traduction')
    ], default='originale')
    
    # Fichier
    fichier = fields.Binary('Fichier', attachment=True)
    nom_fichier = fields.Char('Nom du fichier')
    taille_fichier = fields.Integer('Taille (octets)')
    type_mime = fields.Char('Type MIME')
    
    # Métadonnées
    date_creation = fields.Datetime('Date de création', default=fields.Datetime.now)
    date_modification = fields.Datetime('Date de modification')
    auteur_id = fields.Many2one('res.users', 'Auteur', default=lambda self: self.env.user)
    
    # Sécurité et chiffrement
    confidentiel = fields.Boolean('Confidentiel')
    chiffre = fields.Boolean('Chiffré', default=False)
    hash_fichier = fields.Char('Hash du fichier', help='Hash SHA-256 pour vérification d\'intégrité')
    
    # Versions
    version_ids = fields.One2many('cour.supreme.piece.version', 'piece_id', 'Versions')
    version_courante = fields.Integer('Version courante', default=1)
    
    @api.model
    def create(self, vals):
        if 'numero_ordre' not in vals and 'dossier_id' in vals:
            # Attribution automatique du numéro d'ordre
            last_piece = self.search([('dossier_id', '=', vals['dossier_id'])], 
                                   order='numero_ordre desc', limit=1)
            vals['numero_ordre'] = (last_piece.numero_ordre + 1) if last_piece else 1
        
        piece = super().create(vals)
        
        # Calcul du hash si fichier présent
        if piece.fichier:
            piece._compute_hash_fichier()
        
        return piece
    
    def _compute_hash_fichier(self):
        """Calcule le hash SHA-256 du fichier pour vérification d'intégrité"""
        import hashlib
        import base64
        
        for piece in self:
            if piece.fichier:
                file_data = base64.b64decode(piece.fichier)
                piece.hash_fichier = hashlib.sha256(file_data).hexdigest()
```

### 3. Module cour_supreme_deliberations

#### 3.1 Délibération (cour.supreme.deliberation)
```python
class Deliberation(models.Model):
    _name = 'cour.supreme.deliberation'
    _description = 'Délibération de la Cour Suprême'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    
    dossier_id = fields.Many2one('cour.supreme.dossier', 'Dossier', required=True, ondelete='cascade')
    formation_id = fields.Many2one('cour.supreme.formation', 'Formation', required=True)
    
    # Séance
    date_deliberation = fields.Datetime('Date de délibération', required=True)
    lieu = fields.Char('Lieu', default='Salle des délibérations')
    duree = fields.Float('Durée (heures)')
    
    # Participants
    president_seance_id = fields.Many2one('res.users', 'Président de séance', required=True)
    magistrats_presents_ids = fields.Many2many('res.users', 'deliberation_magistrat_rel',
                                              'deliberation_id', 'magistrat_id', 'Magistrats présents')
    magistrats_absents_ids = fields.Many2many('res.users', 'deliberation_absent_rel',
                                             'deliberation_id', 'magistrat_id', 'Magistrats absents')
    
    # Contenu
    rapport_rapporteur = fields.Html('Rapport du rapporteur')
    conclusions_parquet = fields.Html('Conclusions du parquet')
    observations = fields.Html('Observations')
    
    # Décision
    decision = fields.Selection([
        ('cassation_totale', 'Cassation totale'),
        ('cassation_partielle', 'Cassation partielle'),
        ('rejet', 'Rejet'),
        ('irrecevable', 'Irrecevable'),
        ('desistement', 'Désistement'),
        ('non_lieu', 'Non-lieu à délibérer')
    ], tracking=True)
    
    motifs_decision = fields.Html('Motifs de la décision')
    
    # Votes
    vote_ids = fields.One2many('cour.supreme.vote', 'deliberation_id', 'Votes')
    nb_votes_pour = fields.Integer('Votes pour', compute='_compute_votes')
    nb_votes_contre = fields.Integer('Votes contre', compute='_compute_votes')
    nb_abstentions = fields.Integer('Abstentions', compute='_compute_votes')
    
    # État
    state = fields.Selection([
        ('programmee', 'Programmée'),
        ('en_cours', 'En cours'),
        ('terminee', 'Terminée'),
        ('reportee', 'Reportée'),
        ('annulee', 'Annulée')
    ], default='programmee', tracking=True)
    
    @api.depends('vote_ids.vote')
    def _compute_votes(self):
        for deliberation in self:
            votes = deliberation.vote_ids
            deliberation.nb_votes_pour = len(votes.filtered(lambda v: v.vote == 'pour'))
            deliberation.nb_votes_contre = len(votes.filtered(lambda v: v.vote == 'contre'))
            deliberation.nb_abstentions = len(votes.filtered(lambda v: v.vote == 'abstention'))
```

#### 3.2 Vote (cour.supreme.vote)
```python
class Vote(models.Model):
    _name = 'cour.supreme.vote'
    _description = 'Vote en délibération'
    _rec_name = 'magistrat_id'
    
    deliberation_id = fields.Many2one('cour.supreme.deliberation', 'Délibération', 
                                     required=True, ondelete='cascade')
    magistrat_id = fields.Many2one('res.users', 'Magistrat', required=True)
    
    vote = fields.Selection([
        ('pour', 'Pour'),
        ('contre', 'Contre'),
        ('abstention', 'Abstention')
    ], required=True)
    
    opinion_dissidente = fields.Html('Opinion dissidente')
    date_vote = fields.Datetime('Date du vote', default=fields.Datetime.now)
    
    _sql_constraints = [
        ('unique_vote_magistrat', 'UNIQUE(deliberation_id, magistrat_id)', 
         'Un magistrat ne peut voter qu\'une seule fois par délibération')
    ]
```

### 4. Module cour_supreme_arrets

#### 4.1 Arrêt (cour.supreme.arret)
```python
class Arret(models.Model):
    _name = 'cour.supreme.arret'
    _description = 'Arrêt de la Cour Suprême'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date_arret desc, numero_arret desc'
    
    # Identification
    numero_arret = fields.Char('Numéro d\'arrêt', required=True, readonly=True,
                              default=lambda self: self._generate_numero_arret())
    dossier_id = fields.Many2one('cour.supreme.dossier', 'Dossier', required=True, ondelete='cascade')
    
    # Dates
    date_arret = fields.Date('Date de l\'arrêt', required=True, default=fields.Date.today)
    date_lecture = fields.Date('Date de lecture')
    date_publication = fields.Datetime('Date de publication')
    date_notification = fields.Datetime('Date de notification')
    
    # Formation et magistrats
    formation_id = fields.Many2one('cour.supreme.formation', 'Formation', required=True)
    president_id = fields.Many2one('res.users', 'Président', required=True)
    rapporteur_id = fields.Many2one('res.users', 'Rapporteur', required=True)
    magistrats_ids = fields.Many2many('res.users', 'arret_magistrat_rel',
                                     'arret_id', 'magistrat_id', 'Magistrats')
    
    # Contenu
    contenu_complet = fields.Html('Contenu complet de l\'arrêt')
    dispositif = fields.Html('Dispositif', required=True)
    motifs = fields.Html('Motifs', required=True)
    faits = fields.Html('Faits')
    procedure = fields.Html('Procédure')
    
    # Classification
    matiere = fields.Selection([
        ('civil', 'Droit civil'),
        ('commercial', 'Droit commercial'),
        ('social', 'Droit social'),
        ('penal', 'Droit pénal'),
        ('administratif', 'Droit administratif'),
        ('constitutionnel', 'Droit constitutionnel'),
        ('electoral', 'Droit électoral')
    ])
    
    mots_cles = fields.Char('Mots-clés', help='Mots-clés séparés par des virgules')
    sommaire = fields.Text('Sommaire')
    
    # Publication
    public = fields.Boolean('Arrêt public', default=True)
    publie_bulletin = fields.Boolean('Publié au bulletin')
    publie_site_web = fields.Boolean('Publié sur le site web')
    
    # Versions et révisions
    version_ids = fields.One2many('cour.supreme.arret.version', 'arret_id', 'Versions')
    version_courante = fields.Integer('Version courante', default=1)
    
    # État
    state = fields.Selection([
        ('redaction', 'En rédaction'),
        ('relecture', 'En relecture'),
        ('validation', 'En validation'),
        ('valide', 'Validé'),
        ('publie', 'Publié'),
        ('notifie', 'Notifié')
    ], default='redaction', tracking=True)
    
    # Fichiers générés
    fichier_pdf = fields.Binary('Fichier PDF', attachment=True)
    nom_fichier_pdf = fields.Char('Nom du fichier PDF')
    
    @api.model
    def _generate_numero_arret(self):
        """Génère un numéro d'arrêt unique"""
        year = fields.Date.today().year
        sequence = self.env['ir.sequence'].next_by_code('cour.supreme.arret') or '0001'
        return f"Arrêt n°{sequence}/{year}"
    
    def action_generer_pdf(self):
        """Génère le PDF de l'arrêt"""
        # Logique de génération PDF
        pass
    
    def action_publier(self):
        """Publie l'arrêt"""
        self.write({
            'state': 'publie',
            'date_publication': fields.Datetime.now(),
            'publie_site_web': True
        })
        # Logique de publication
```

#### 4.2 Version d'Arrêt (cour.supreme.arret.version)
```python
class ArretVersion(models.Model):
    _name = 'cour.supreme.arret.version'
    _description = 'Version d\'arrêt'
    _order = 'version desc'
    
    arret_id = fields.Many2one('cour.supreme.arret', 'Arrêt', required=True, ondelete='cascade')
    version = fields.Integer('Numéro de version', required=True)
    
    contenu = fields.Html('Contenu')
    dispositif = fields.Html('Dispositif')
    motifs = fields.Html('Motifs')
    
    auteur_id = fields.Many2one('res.users', 'Auteur', required=True, default=lambda self: self.env.user)
    date_creation = fields.Datetime('Date de création', default=fields.Datetime.now)
    commentaire = fields.Text('Commentaire de version')
    
    active = fields.Boolean('Version active', default=True)
```

## Index et Contraintes de Performance

### Index Recommandés
```sql
-- Index pour les recherches fréquentes
CREATE INDEX idx_dossier_numero ON cour_supreme_dossier(numero);
CREATE INDEX idx_dossier_type_state ON cour_supreme_dossier(type_pourvoi, state);
CREATE INDEX idx_dossier_formation ON cour_supreme_dossier(formation_id);
CREATE INDEX idx_dossier_rapporteur ON cour_supreme_dossier(rapporteur_id);
CREATE INDEX idx_dossier_date_enregistrement ON cour_supreme_dossier(date_enregistrement);

CREATE INDEX idx_arret_numero ON cour_supreme_arret(numero_arret);
CREATE INDEX idx_arret_date ON cour_supreme_arret(date_arret);
CREATE INDEX idx_arret_public ON cour_supreme_arret(public) WHERE public = TRUE;
CREATE INDEX idx_arret_matiere ON cour_supreme_arret(matiere);

CREATE INDEX idx_piece_dossier ON cour_supreme_piece(dossier_id);
CREATE INDEX idx_piece_type ON cour_supreme_piece(type_piece);

-- Index pour les recherches full-text
CREATE INDEX idx_arret_contenu_gin ON cour_supreme_arret USING gin(to_tsvector('french', contenu_complet));
CREATE INDEX idx_arret_mots_cles_gin ON cour_supreme_arret USING gin(to_tsvector('french', mots_cles));
```

### Contraintes de Données
```sql
-- Contraintes d'intégrité
ALTER TABLE cour_supreme_dossier 
ADD CONSTRAINT check_dates_coherentes 
CHECK (date_attribution IS NULL OR date_attribution >= date_enregistrement);

ALTER TABLE cour_supreme_arret 
ADD CONSTRAINT check_date_arret_coherente 
CHECK (date_lecture IS NULL OR date_lecture >= date_arret);

-- Contraintes de sécurité
ALTER TABLE cour_supreme_piece 
ADD CONSTRAINT check_taille_fichier 
CHECK (taille_fichier IS NULL OR taille_fichier <= 104857600); -- 100 MB max
```

## Vues Matérialisées pour Performance

### Vue des Statistiques de Dossiers
```sql
CREATE MATERIALIZED VIEW vue_stats_dossiers AS
SELECT 
    formation_id,
    type_pourvoi,
    state,
    COUNT(*) as nb_dossiers,
    AVG(EXTRACT(EPOCH FROM (COALESCE(date_cloture, NOW()) - date_enregistrement))/86400) as delai_moyen_jours,
    COUNT(CASE WHEN date_limite_deliberation < CURRENT_DATE AND state NOT IN ('arret_rendu', 'clos', 'archive') THEN 1 END) as nb_retards
FROM cour_supreme_dossier 
GROUP BY formation_id, type_pourvoi, state;

CREATE UNIQUE INDEX ON vue_stats_dossiers (formation_id, type_pourvoi, state);
```

### Vue de Recherche Jurisprudentielle
```sql
CREATE MATERIALIZED VIEW vue_jurisprudence AS
SELECT 
    a.id,
    a.numero_arret,
    a.date_arret,
    a.matiere,
    a.mots_cles,
    a.sommaire,
    d.type_pourvoi,
    f.name as formation_name,
    to_tsvector('french', a.contenu_complet) as contenu_search,
    to_tsvector('french', a.mots_cles || ' ' || COALESCE(a.sommaire, '')) as meta_search
FROM cour_supreme_arret a
JOIN cour_supreme_dossier d ON a.dossier_id = d.id
JOIN cour_supreme_formation f ON a.formation_id = f.id
WHERE a.public = TRUE AND a.state = 'publie';

CREATE INDEX ON vue_jurisprudence USING gin(contenu_search);
CREATE INDEX ON vue_jurisprudence USING gin(meta_search);
```

## Sécurité des Données

### Chiffrement des Champs Sensibles
```python
# Exemple d'implémentation du chiffrement
from cryptography.fernet import Fernet
import base64

class EncryptedField(fields.Text):
    """Champ texte chiffré"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.encrypt = kwargs.get('encrypt', True)
    
    def convert_to_column(self, value, record, values=None, validate=True):
        if self.encrypt and value:
            # Chiffrement de la valeur
            key = self._get_encryption_key()
            f = Fernet(key)
            encrypted_value = f.encrypt(value.encode())
            return base64.b64encode(encrypted_value).decode()
        return super().convert_to_column(value, record, values, validate)
    
    def convert_to_cache(self, value, record, validate=True):
        if self.encrypt and value:
            # Déchiffrement de la valeur
            try:
                key = self._get_encryption_key()
                f = Fernet(key)
                encrypted_data = base64.b64decode(value.encode())
                decrypted_value = f.decrypt(encrypted_data).decode()
                return decrypted_value
            except:
                return value  # Retourne la valeur non chiffrée en cas d'erreur
        return super().convert_to_cache(value, record, validate)
    
    def _get_encryption_key(self):
        # Récupération de la clé de chiffrement depuis la configuration
        return self.env['cour.supreme.config'].get_param('encryption_key')
```

### Audit Trail
```python
class AuditMixin(models.AbstractModel):
    _name = 'cour.supreme.audit.mixin'
    _description = 'Mixin pour audit trail'
    
    # Champs d'audit automatiques
    create_uid = fields.Many2one('res.users', 'Créé par', readonly=True)
    create_date = fields.Datetime('Créé le', readonly=True)
    write_uid = fields.Many2one('res.users', 'Modifié par', readonly=True)
    write_date = fields.Datetime('Modifié le', readonly=True)
    
    def write(self, vals):
        # Log des modifications
        for record in self:
            self._log_changes(record, vals)
        return super().write(vals)
    
    def _log_changes(self, record, vals):
        """Enregistre les modifications dans le log d'audit"""
        audit_log = self.env['cour.supreme.audit.log']
        for field, new_value in vals.items():
            if hasattr(record, field):
                old_value = getattr(record, field)
                if old_value != new_value:
                    audit_log.create({
                        'model': record._name,
                        'res_id': record.id,
                        'field': field,
                        'old_value': str(old_value),
                        'new_value': str(new_value),
                        'user_id': self.env.user.id,
                        'date': fields.Datetime.now()
                    })
```

Ce modèle de données complet fournit une base solide pour le développement du module Odoo 18 CE de la Cour Suprême du Sénégal, avec une attention particulière portée à la performance, la sécurité et l'intégrité des données judiciaires.