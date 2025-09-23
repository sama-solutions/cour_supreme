# -*- coding: utf-8 -*-

from odoo.tests.common import TransactionCase
from odoo.exceptions import ValidationError, UserError
from datetime import datetime, timedelta
import logging

_logger = logging.getLogger(__name__)


class TestEtatCivilNaissance(TransactionCase):
    """Tests pour le modèle etat_civil.naissance"""

    def setUp(self):
        super().setUp()
        
        # Créer des utilisateurs
        self.officier = self.env['res.users'].create({
            'name': 'Officier Naissance Test',
            'login': 'officier_naissance_test',
            'email': 'officier.naissance@test.com',
            'groups_id': [(6, 0, [self.env.ref('mairie_etat_civil.group_etat_civil_officier').id])]
        })
        
        # Créer des citoyens
        self.pere = self.env['res.partner'].create({
            'name': 'Moussa DIOP',
            'is_company': False,
            'birthdate': datetime(1990, 5, 15).date(),
            'phone': '+221771234567'
        })
        
        self.mere = self.env['res.partner'].create({
            'name': 'Awa FALL',
            'is_company': False,
            'birthdate': datetime(1992, 8, 20).date(),
            'phone': '+221779876543'
        })
        
        self.declarant = self.env['res.partner'].create({
            'name': 'Fatou SALL',
            'is_company': False,
            'phone': '+221775555555'
        })
        
        # Créer un registre
        self.registre = self.env['etat_civil.registre'].create({
            'name': 'Registre Naissances 2024',
            'type_acte': 'naissance',
            'annee': 2024,
            'numero_registre': 1,
            'numero_debut': 1,
            'numero_fin': 1000,
            'date_ouverture': datetime.now().date(),
            'officier_ouverture_id': self.officier.id,
            'state': 'ouvert'
        })
        
        # Créer un acte de base
        self.acte = self.env['etat_civil.acte'].create({
            'type_acte': 'naissance',
            'personne_principale_id': self.pere.id,  # Temporaire
            'declarant_id': self.declarant.id,
            'date_acte': datetime.now().date(),
            'lieu_acte': 'Hôpital Principal de Dakar',
            'date_declaration': datetime.now().date(),
            'registre_id': self.registre.id,
            'officier_id': self.officier.id
        })

    def test_01_creation_naissance_complete(self):
        """Test création d'une naissance complète"""
        _logger.info("=== Test 01: Création naissance complète ===")
        
        naissance = self.env['etat_civil.naissance'].create({
            'acte_id': self.acte.id,
            'nom_enfant': 'DIOP',
            'prenoms_enfant': 'Amadou Moustapha',
            'sexe': 'M',
            'date_naissance': datetime.now().date(),
            'lieu_naissance': 'Hôpital Principal de Dakar',
            'pere_id': self.pere.id,
            'mere_id': self.mere.id,
            'declarant_id': self.declarant.id,
            'qualite_declarant': 'pere',
            'poids_naissance': 3.2,
            'taille_naissance': 50
        })
        
        # Vérifications
        self.assertTrue(naissance.nom_complet_enfant, "Le nom complet doit être généré")
        self.assertEqual(naissance.nom_complet_enfant, 'Amadou Moustapha DIOP')
        self.assertTrue(naissance.pere_nom, "Le nom du père doit être renseigné")
        self.assertTrue(naissance.mere_nom, "Le nom de la mère doit être renseigné")
        self.assertTrue(naissance.pere_age > 0, "L'âge du père doit être calculé")
        self.assertTrue(naissance.mere_age > 0, "L'âge de la mère doit être calculé")
        
        _logger.info(f"Naissance créée: {naissance.nom_complet_enfant}")

    def test_02_calcul_ages_parents(self):
        """Test calcul des âges des parents"""
        _logger.info("=== Test 02: Calcul âges parents ===")
        
        naissance = self.env['etat_civil.naissance'].create({
            'acte_id': self.acte.id,
            'nom_enfant': 'DIOP',
            'prenoms_enfant': 'Fatou',
            'sexe': 'F',
            'date_naissance': datetime.now().date(),
            'lieu_naissance': 'Dakar',
            'pere_id': self.pere.id,
            'mere_id': self.mere.id,
            'declarant_id': self.declarant.id,
            'qualite_declarant': 'mere'
        })
        
        # Vérifications des âges
        age_pere_attendu = (datetime.now().date() - self.pere.birthdate).days // 365
        age_mere_attendu = (datetime.now().date() - self.mere.birthdate).days // 365
        
        self.assertEqual(naissance.pere_age, age_pere_attendu, f"L'âge du père doit être {age_pere_attendu}")
        self.assertEqual(naissance.mere_age, age_mere_attendu, f"L'âge de la mère doit être {age_mere_attendu}")
        
        _logger.info(f"Âges calculés - Père: {naissance.pere_age} ans, Mère: {naissance.mere_age} ans")

    def test_03_delai_declaration(self):
        """Test calcul du délai de déclaration"""
        _logger.info("=== Test 03: Délai de déclaration ===")
        
        # Naissance déclarée avec 10 jours de retard
        date_naissance = datetime.now().date() - timedelta(days=10)
        
        naissance = self.env['etat_civil.naissance'].create({
            'acte_id': self.acte.id,
            'nom_enfant': 'FALL',
            'prenoms_enfant': 'Ousmane',
            'sexe': 'M',
            'date_naissance': date_naissance,
            'lieu_naissance': 'Dakar',
            'mere_id': self.mere.id,
            'declarant_id': self.declarant.id,
            'qualite_declarant': 'mere'
        })
        
        # Vérifications
        self.assertEqual(naissance.delai_declaration, 10, "Le délai doit être de 10 jours")
        
        _logger.info(f"Délai de déclaration: {naissance.delai_declaration} jours")

    def test_04_naissance_multiple(self):
        """Test gestion des naissances multiples"""
        _logger.info("=== Test 04: Naissances multiples ===")
        
        # Créer des jumeaux
        jumeau1 = self.env['etat_civil.naissance'].create({
            'acte_id': self.acte.id,
            'nom_enfant': 'DIOP',
            'prenoms_enfant': 'Moussa',
            'sexe': 'M',
            'date_naissance': datetime.now().date(),
            'lieu_naissance': 'Dakar',
            'pere_id': self.pere.id,
            'mere_id': self.mere.id,
            'declarant_id': self.declarant.id,
            'qualite_declarant': 'pere',
            'naissance_multiple': True,
            'rang_naissance': 1,
            'nb_enfants_total': 2
        })
        
        # Créer un second acte pour le jumeau 2
        acte2 = self.env['etat_civil.acte'].create({
            'type_acte': 'naissance',
            'personne_principale_id': self.pere.id,
            'declarant_id': self.declarant.id,
            'date_acte': datetime.now().date(),
            'lieu_acte': 'Dakar',
            'date_declaration': datetime.now().date(),
            'registre_id': self.registre.id,
            'officier_id': self.officier.id
        })
        
        jumeau2 = self.env['etat_civil.naissance'].create({
            'acte_id': acte2.id,
            'nom_enfant': 'DIOP',
            'prenoms_enfant': 'Moustafa',
            'sexe': 'M',
            'date_naissance': datetime.now().date(),
            'lieu_naissance': 'Dakar',
            'pere_id': self.pere.id,
            'mere_id': self.mere.id,
            'declarant_id': self.declarant.id,
            'qualite_declarant': 'pere',
            'naissance_multiple': True,
            'rang_naissance': 2,
            'nb_enfants_total': 2
        })
        
        # Vérifications
        self.assertTrue(jumeau1.naissance_multiple, "Doit être marqué comme naissance multiple")
        self.assertTrue(jumeau2.naissance_multiple, "Doit être marqué comme naissance multiple")
        self.assertEqual(jumeau1.rang_naissance, 1, "Le rang doit être 1")
        self.assertEqual(jumeau2.rang_naissance, 2, "Le rang doit être 2")
        
        _logger.info(f"Jumeaux créés: {jumeau1.nom_complet_enfant} et {jumeau2.nom_complet_enfant}")

    def test_05_reconnaissance_paternelle(self):
        """Test reconnaissance paternelle"""
        _logger.info("=== Test 05: Reconnaissance paternelle ===")
        
        naissance = self.env['etat_civil.naissance'].create({
            'acte_id': self.acte.id,
            'nom_enfant': 'FALL',
            'prenoms_enfant': 'Aissatou',
            'sexe': 'F',
            'date_naissance': datetime.now().date(),
            'lieu_naissance': 'Dakar',
            'mere_id': self.mere.id,
            'declarant_id': self.declarant.id,
            'qualite_declarant': 'mere',
            'reconnaissance_paternelle': True,
            'date_reconnaissance': datetime.now().date(),
            'pere_id': self.pere.id
        })
        
        # Vérifications
        self.assertTrue(naissance.reconnaissance_paternelle, "La reconnaissance doit être marquée")
        self.assertTrue(naissance.date_reconnaissance, "La date de reconnaissance doit être définie")
        self.assertTrue(naissance.pere_nom, "Le nom du père doit être renseigné après reconnaissance")
        
        _logger.info(f"Reconnaissance paternelle validée pour {naissance.nom_complet_enfant}")

    def test_06_creation_contact_enfant(self):
        """Test création automatique du contact enfant"""
        _logger.info("=== Test 06: Création contact enfant ===")
        
        naissance = self.env['etat_civil.naissance'].create({
            'acte_id': self.acte.id,
            'nom_enfant': 'DIOP',
            'prenoms_enfant': 'Khadija',
            'sexe': 'F',
            'date_naissance': datetime.now().date(),
            'lieu_naissance': 'Dakar',
            'pere_id': self.pere.id,
            'mere_id': self.mere.id,
            'declarant_id': self.declarant.id,
            'qualite_declarant': 'pere'
        })
        
        # Créer le contact enfant
        naissance.action_creer_contact_enfant()
        
        # Vérifications
        enfant = self.env['res.partner'].search([
            ('name', '=', 'Khadija DIOP'),
            ('parent_id', '=', self.pere.id)
        ])
        
        self.assertTrue(enfant, "Le contact enfant doit être créé")
        self.assertEqual(enfant.birthdate, naissance.date_naissance, "La date de naissance doit correspondre")
        
        _logger.info(f"Contact enfant créé: {enfant.name}")

    def test_07_etablissement_filiation(self):
        """Test établissement de la filiation"""
        _logger.info("=== Test 07: Établissement filiation ===")
        
        naissance = self.env['etat_civil.naissance'].create({
            'acte_id': self.acte.id,
            'nom_enfant': 'DIOP',
            'prenoms_enfant': 'Ibrahima',
            'sexe': 'M',
            'date_naissance': datetime.now().date(),
            'lieu_naissance': 'Dakar',
            'pere_id': self.pere.id,
            'mere_id': self.mere.id,
            'declarant_id': self.declarant.id,
            'qualite_declarant': 'pere'
        })
        
        # Créer le contact enfant d'abord
        naissance.action_creer_contact_enfant()
        
        # Établir la filiation
        naissance.action_etablir_filiation()
        
        # Vérifications
        enfant = self.env['res.partner'].search([('name', '=', 'Ibrahima DIOP')])
        self.assertEqual(enfant.parent_id, self.pere, "Le père doit être défini comme parent")
        
        _logger.info(f"Filiation établie pour {enfant.name}")

    def test_08_contraintes_validation(self):
        """Test des contraintes de validation"""
        _logger.info("=== Test 08: Contraintes validation ===")
        
        # Test date de naissance future (doit échouer)
        with self.assertRaises(ValidationError):
            self.env['etat_civil.naissance'].create({
                'acte_id': self.acte.id,
                'nom_enfant': 'TEST',
                'prenoms_enfant': 'Test',
                'sexe': 'M',
                'date_naissance': datetime.now().date() + timedelta(days=1),  # Future
                'lieu_naissance': 'Dakar',
                'mere_id': self.mere.id,
                'declarant_id': self.declarant.id,
                'qualite_declarant': 'mere'
            })
        
        _logger.info("Contrainte date future validée")

    def test_09_informations_medicales(self):
        """Test des informations médicales"""
        _logger.info("=== Test 09: Informations médicales ===")
        
        naissance = self.env['etat_civil.naissance'].create({
            'acte_id': self.acte.id,
            'nom_enfant': 'DIOP',
            'prenoms_enfant': 'Mariama',
            'sexe': 'F',
            'date_naissance': datetime.now().date(),
            'lieu_naissance': 'Hôpital Principal',
            'pere_id': self.pere.id,
            'mere_id': self.mere.id,
            'declarant_id': self.declarant.id,
            'qualite_declarant': 'pere',
            'poids_naissance': 3.5,
            'taille_naissance': 52,
            'medecin_accoucheur': 'Dr. Aminata SALL',
            'sage_femme': 'Mme Fatou DIAGNE',
            'etablissement_naissance': 'Hôpital Principal de Dakar'
        })
        
        # Vérifications
        self.assertEqual(naissance.poids_naissance, 3.5, "Le poids doit être 3.5 kg")
        self.assertEqual(naissance.taille_naissance, 52, "La taille doit être 52 cm")
        self.assertTrue(naissance.medecin_accoucheur, "Le médecin doit être renseigné")
        
        _logger.info(f"Informations médicales: {naissance.poids_naissance}kg, {naissance.taille_naissance}cm")

    def test_10_statistiques_naissances(self):
        """Test des statistiques des naissances"""
        _logger.info("=== Test 10: Statistiques naissances ===")
        
        # Créer plusieurs naissances
        for i in range(5):
            acte = self.env['etat_civil.acte'].create({
                'type_acte': 'naissance',
                'personne_principale_id': self.pere.id,
                'declarant_id': self.declarant.id,
                'date_acte': datetime.now().date(),
                'lieu_acte': 'Dakar',
                'date_declaration': datetime.now().date(),
                'registre_id': self.registre.id,
                'officier_id': self.officier.id
            })
            
            self.env['etat_civil.naissance'].create({
                'acte_id': acte.id,
                'nom_enfant': f'ENFANT{i}',
                'prenoms_enfant': f'Prenom{i}',
                'sexe': 'M' if i % 2 == 0 else 'F',
                'date_naissance': datetime.now().date(),
                'lieu_naissance': 'Dakar',
                'mere_id': self.mere.id,
                'declarant_id': self.declarant.id,
                'qualite_declarant': 'mere'
            })
        
        # Obtenir les statistiques
        date_debut = datetime.now().date().replace(day=1)
        date_fin = datetime.now().date()
        stats = self.env['etat_civil.naissance'].get_statistiques_naissances(date_debut, date_fin)
        
        # Vérifications
        self.assertEqual(stats['total'], 5, "5 naissances doivent être comptées")
        self.assertIn('par_sexe', stats, "Les statistiques par sexe doivent être présentes")
        
        _logger.info(f"Statistiques naissances: {stats}")

    def tearDown(self):
        """Nettoyage après les tests"""
        super().tearDown()
        _logger.info("=== Fin des tests etat_civil.naissance ===")