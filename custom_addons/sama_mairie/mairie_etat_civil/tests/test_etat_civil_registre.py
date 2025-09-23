# -*- coding: utf-8 -*-

from odoo.tests.common import TransactionCase
from odoo.exceptions import ValidationError, UserError
from datetime import datetime, timedelta
import logging

_logger = logging.getLogger(__name__)


class TestEtatCivilRegistre(TransactionCase):
    """Tests pour le modèle etat_civil.registre"""

    def setUp(self):
        super().setUp()
        
        # Créer un utilisateur officier
        self.officier = self.env['res.users'].create({
            'name': 'Officier Registre Test',
            'login': 'officier_registre_test',
            'email': 'officier.registre@test.com',
            'groups_id': [(6, 0, [self.env.ref('mairie_etat_civil.group_etat_civil_officier').id])]
        })

    def test_01_creation_registre(self):
        """Test création d'un registre"""
        _logger.info("=== Test 01: Création registre ===")
        
        registre = self.env['etat_civil.registre'].create({
            'type_acte': 'naissance',
            'annee': 2024,
            'numero_registre': 1,
            'numero_debut': 1,
            'numero_fin': 1000,
            'date_ouverture': datetime.now().date(),
            'officier_ouverture_id': self.officier.id
        })
        
        # Vérifications
        self.assertTrue(registre.name, "Le nom du registre doit être généré")
        self.assertEqual(registre.state, 'ouvert', "L'état initial doit être 'ouvert'")
        self.assertEqual(registre.numero_courant, 1, "Le numéro courant doit être 1")
        self.assertEqual(registre.nb_actes, 0, "Le nombre d'actes doit être 0")
        
        _logger.info(f"Registre créé: {registre.name} - État: {registre.state}")

    def test_02_calcul_taux_remplissage(self):
        """Test calcul du taux de remplissage"""
        _logger.info("=== Test 02: Calcul taux de remplissage ===")
        
        registre = self.env['etat_civil.registre'].create({
            'type_acte': 'naissance',
            'annee': 2024,
            'numero_registre': 1,
            'numero_debut': 1,
            'numero_fin': 100,
            'date_ouverture': datetime.now().date(),
            'officier_ouverture_id': self.officier.id
        })
        
        # Simuler l'ajout de 25 actes
        registre.numero_courant = 26  # 25 actes + 1
        
        # Vérifications
        self.assertEqual(registre.taux_remplissage, 25.0, "Le taux de remplissage doit être 25%")
        self.assertEqual(registre.capacite_restante, 75, "La capacité restante doit être 75")
        
        _logger.info(f"Taux de remplissage: {registre.taux_remplissage}% - Capacité restante: {registre.capacite_restante}")

    def test_03_cloture_registre(self):
        """Test clôture d'un registre"""
        _logger.info("=== Test 03: Clôture registre ===")
        
        registre = self.env['etat_civil.registre'].create({
            'type_acte': 'naissance',
            'annee': 2024,
            'numero_registre': 1,
            'numero_debut': 1,
            'numero_fin': 100,
            'date_ouverture': datetime.now().date(),
            'officier_ouverture_id': self.officier.id
        })
        
        # Clôturer le registre
        registre.with_user(self.officier).action_cloturer()
        
        # Vérifications
        self.assertEqual(registre.state, 'clos', "L'état doit être 'clos'")
        self.assertTrue(registre.date_cloture, "La date de clôture doit être définie")
        self.assertEqual(registre.officier_cloture_id, self.officier, "L'officier de clôture doit être défini")
        
        _logger.info(f"Registre clôturé: {registre.name} - Date: {registre.date_cloture}")

    def test_04_archivage_registre(self):
        """Test archivage d'un registre"""
        _logger.info("=== Test 04: Archivage registre ===")
        
        registre = self.env['etat_civil.registre'].create({
            'type_acte': 'naissance',
            'annee': 2024,
            'numero_registre': 1,
            'numero_debut': 1,
            'numero_fin': 100,
            'date_ouverture': datetime.now().date(),
            'officier_ouverture_id': self.officier.id
        })
        
        # Clôturer puis archiver
        registre.with_user(self.officier).action_cloturer()
        registre.with_user(self.officier).action_archiver()
        
        # Vérifications
        self.assertEqual(registre.state, 'archive', "L'état doit être 'archive'")
        self.assertTrue(registre.date_archivage, "La date d'archivage doit être définie")
        
        _logger.info(f"Registre archivé: {registre.name} - Date: {registre.date_archivage}")

    def test_05_contraintes_validation(self):
        """Test des contraintes de validation"""
        _logger.info("=== Test 05: Contraintes validation ===")
        
        # Test numéro début > numéro fin (doit échouer)
        with self.assertRaises(ValidationError):
            self.env['etat_civil.registre'].create({
                'type_acte': 'naissance',
                'annee': 2024,
                'numero_registre': 1,
                'numero_debut': 100,
                'numero_fin': 50,  # Erreur: fin < début
                'date_ouverture': datetime.now().date(),
                'officier_ouverture_id': self.officier.id
            })
        
        _logger.info("Contrainte numérotation validée")

    def test_06_unicite_registre(self):
        """Test unicité du registre par type et année"""
        _logger.info("=== Test 06: Unicité registre ===")
        
        # Créer le premier registre
        registre1 = self.env['etat_civil.registre'].create({
            'type_acte': 'naissance',
            'annee': 2024,
            'numero_registre': 1,
            'numero_debut': 1,
            'numero_fin': 500,
            'date_ouverture': datetime.now().date(),
            'officier_ouverture_id': self.officier.id
        })
        
        # Tenter de créer un doublon (doit échouer)
        with self.assertRaises(ValidationError):
            self.env['etat_civil.registre'].create({
                'type_acte': 'naissance',
                'annee': 2024,
                'numero_registre': 1,  # Même numéro
                'numero_debut': 501,
                'numero_fin': 1000,
                'date_ouverture': datetime.now().date(),
                'officier_ouverture_id': self.officier.id
            })
        
        _logger.info("Contrainte unicité validée")

    def test_07_workflow_complet_registre(self):
        """Test du workflow complet d'un registre"""
        _logger.info("=== Test 07: Workflow complet registre ===")
        
        registre = self.env['etat_civil.registre'].create({
            'type_acte': 'naissance',
            'annee': 2024,
            'numero_registre': 1,
            'numero_debut': 1,
            'numero_fin': 100,
            'date_ouverture': datetime.now().date(),
            'officier_ouverture_id': self.officier.id
        })
        
        # Workflow complet
        self.assertEqual(registre.state, 'ouvert')
        
        registre.with_user(self.officier).action_cloturer()
        self.assertEqual(registre.state, 'clos')
        
        registre.with_user(self.officier).action_archiver()
        self.assertEqual(registre.state, 'archive')
        
        _logger.info(f"Workflow registre validé: ouvert → clos → archive")

    def test_08_generation_automatique_registres(self):
        """Test génération automatique des registres annuels"""
        _logger.info("=== Test 08: Génération automatique registres ===")
        
        # Générer les registres pour 2024
        registres = self.env['etat_civil.registre'].generer_registres_annuels(2024, self.officier.id)
        
        # Vérifications
        self.assertEqual(len(registres), 3, "3 registres doivent être créés (naissance, mariage, décès)")
        
        types_actes = registres.mapped('type_acte')
        self.assertIn('naissance', types_actes, "Registre naissances doit être créé")
        self.assertIn('mariage', types_actes, "Registre mariages doit être créé")
        self.assertIn('deces', types_actes, "Registre décès doit être créé")
        
        _logger.info(f"Registres générés: {types_actes}")

    def test_09_cloture_automatique_annuelle(self):
        """Test clôture automatique en fin d'année"""
        _logger.info("=== Test 09: Clôture automatique annuelle ===")
        
        # Créer un registre de l'année précédente
        registre_2023 = self.env['etat_civil.registre'].create({
            'type_acte': 'naissance',
            'annee': 2023,
            'numero_registre': 1,
            'numero_debut': 1,
            'numero_fin': 1000,
            'date_ouverture': datetime(2023, 1, 1).date(),
            'officier_ouverture_id': self.officier.id
        })
        
        # Exécuter la clôture automatique
        self.env['etat_civil.registre'].cloturer_registres_annee_precedente()
        
        # Vérifications
        registre_2023.refresh()
        self.assertEqual(registre_2023.state, 'clos', "Le registre 2023 doit être clos")
        
        _logger.info(f"Clôture automatique validée pour registre {registre_2023.name}")

    def test_10_statistiques_registre(self):
        """Test des statistiques du registre"""
        _logger.info("=== Test 10: Statistiques registre ===")
        
        registre = self.env['etat_civil.registre'].create({
            'type_acte': 'naissance',
            'annee': 2024,
            'numero_registre': 1,
            'numero_debut': 1,
            'numero_fin': 100,
            'date_ouverture': datetime.now().date(),
            'officier_ouverture_id': self.officier.id
        })
        
        # Obtenir les statistiques
        stats = registre.get_statistiques_registre()
        
        # Vérifications
        self.assertIn('nb_actes_total', stats, "Les statistiques doivent contenir le nombre total d'actes")
        self.assertIn('nb_actes_valides', stats, "Les statistiques doivent contenir le nombre d'actes validés")
        self.assertIn('taux_remplissage', stats, "Les statistiques doivent contenir le taux de remplissage")
        
        _logger.info(f"Statistiques registre: {stats}")

    def tearDown(self):
        """Nettoyage après les tests"""
        super().tearDown()
        _logger.info("=== Fin des tests etat_civil.registre ===")