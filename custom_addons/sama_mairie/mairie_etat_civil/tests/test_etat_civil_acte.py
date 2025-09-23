# -*- coding: utf-8 -*-

from odoo.tests.common import TransactionCase
from odoo.exceptions import ValidationError, UserError
from datetime import datetime, timedelta
import logging

_logger = logging.getLogger(__name__)


class TestEtatCivilActe(TransactionCase):
    """Tests pour le modèle etat_civil.acte"""

    def setUp(self):
        super().setUp()
        
        # Créer des données de test
        self.company = self.env.ref('base.main_company')
        
        # Créer un utilisateur officier
        self.officier = self.env['res.users'].create({
            'name': 'Officier Test',
            'login': 'officier_test',
            'email': 'officier@test.com',
            'groups_id': [(6, 0, [self.env.ref('mairie_etat_civil.group_etat_civil_officier').id])]
        })
        
        # Créer un citoyen
        self.citoyen = self.env['res.partner'].create({
            'name': 'Amadou DIOP',
            'is_company': False,
            'phone': '+221771234567',
            'email': 'amadou.diop@test.com'
        })
        
        # Créer un déclarant
        self.declarant = self.env['res.partner'].create({
            'name': 'Fatou FALL',
            'is_company': False,
            'phone': '+221779876543'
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

    def test_01_creation_acte_naissance(self):
        """Test création d'un acte de naissance"""
        _logger.info("=== Test 01: Création acte de naissance ===")
        
        acte = self.env['etat_civil.acte'].create({
            'type_acte': 'naissance',
            'personne_principale_id': self.citoyen.id,
            'declarant_id': self.declarant.id,
            'date_acte': datetime.now().date(),
            'lieu_acte': 'Dakar',
            'date_declaration': datetime.now().date(),
            'registre_id': self.registre.id,
            'officier_id': self.officier.id
        })
        
        # Vérifications
        self.assertTrue(acte.name, "Le nom de l'acte doit être généré")
        self.assertEqual(acte.state, 'brouillon', "L'état initial doit être 'brouillon'")
        self.assertEqual(acte.numero_registre, 1, "Le numéro dans le registre doit être 1")
        self.assertTrue(acte.date_enregistrement, "La date d'enregistrement doit être définie")
        
        _logger.info(f"Acte créé: {acte.name} - État: {acte.state}")

    def test_02_validation_acte(self):
        """Test validation d'un acte"""
        _logger.info("=== Test 02: Validation acte ===")
        
        acte = self.env['etat_civil.acte'].create({
            'type_acte': 'naissance',
            'personne_principale_id': self.citoyen.id,
            'declarant_id': self.declarant.id,
            'date_acte': datetime.now().date(),
            'lieu_acte': 'Dakar',
            'date_declaration': datetime.now().date(),
            'registre_id': self.registre.id,
            'officier_id': self.officier.id
        })
        
        # Valider l'acte
        acte.with_user(self.officier).action_valider()
        
        # Vérifications
        self.assertEqual(acte.state, 'valide', "L'état doit être 'valide'")
        self.assertTrue(acte.date_validation, "La date de validation doit être définie")
        
        _logger.info(f"Acte validé: {acte.name} - État: {acte.state}")

    def test_03_transcription_acte(self):
        """Test transcription d'un acte"""
        _logger.info("=== Test 03: Transcription acte ===")
        
        acte = self.env['etat_civil.acte'].create({
            'type_acte': 'naissance',
            'personne_principale_id': self.citoyen.id,
            'declarant_id': self.declarant.id,
            'date_acte': datetime.now().date(),
            'lieu_acte': 'Dakar',
            'date_declaration': datetime.now().date(),
            'registre_id': self.registre.id,
            'officier_id': self.officier.id
        })
        
        # Valider puis transcrire
        acte.with_user(self.officier).action_valider()
        acte.with_user(self.officier).action_transcrire()
        
        # Vérifications
        self.assertEqual(acte.state, 'transcrit', "L'état doit être 'transcrit'")
        self.assertTrue(acte.date_transcription, "La date de transcription doit être définie")
        
        _logger.info(f"Acte transcrit: {acte.name} - État: {acte.state}")

    def test_04_delai_declaration(self):
        """Test calcul du délai de déclaration"""
        _logger.info("=== Test 04: Délai de déclaration ===")
        
        # Acte avec délai normal (5 jours)
        date_acte = datetime.now().date() - timedelta(days=5)
        acte = self.env['etat_civil.acte'].create({
            'type_acte': 'naissance',
            'personne_principale_id': self.citoyen.id,
            'declarant_id': self.declarant.id,
            'date_acte': date_acte,
            'lieu_acte': 'Dakar',
            'date_declaration': datetime.now().date(),
            'registre_id': self.registre.id,
            'officier_id': self.officier.id
        })
        
        # Vérifications
        self.assertEqual(acte.delai_declaration, 5, "Le délai doit être de 5 jours")
        
        _logger.info(f"Délai calculé: {acte.delai_declaration} jours")

    def test_05_contraintes_validation(self):
        """Test des contraintes de validation"""
        _logger.info("=== Test 05: Contraintes de validation ===")
        
        # Test date d'acte future (doit échouer)
        with self.assertRaises(ValidationError):
            self.env['etat_civil.acte'].create({
                'type_acte': 'naissance',
                'personne_principale_id': self.citoyen.id,
                'declarant_id': self.declarant.id,
                'date_acte': datetime.now().date() + timedelta(days=1),
                'lieu_acte': 'Dakar',
                'date_declaration': datetime.now().date(),
                'registre_id': self.registre.id,
                'officier_id': self.officier.id
            })
        
        _logger.info("Contrainte date future validée")

    def test_06_numerotation_registre(self):
        """Test de la numérotation dans le registre"""
        _logger.info("=== Test 06: Numérotation registre ===")
        
        # Créer plusieurs actes
        actes = []
        for i in range(3):
            acte = self.env['etat_civil.acte'].create({
                'type_acte': 'naissance',
                'personne_principale_id': self.citoyen.id,
                'declarant_id': self.declarant.id,
                'date_acte': datetime.now().date(),
                'lieu_acte': 'Dakar',
                'date_declaration': datetime.now().date(),
                'registre_id': self.registre.id,
                'officier_id': self.officier.id
            })
            actes.append(acte)
        
        # Vérifier la numérotation séquentielle
        for i, acte in enumerate(actes):
            self.assertEqual(acte.numero_registre, i + 1, f"Le numéro doit être {i + 1}")
        
        _logger.info(f"Numérotation séquentielle validée: {[a.numero_registre for a in actes]}")

    def test_07_workflow_complet(self):
        """Test du workflow complet d'un acte"""
        _logger.info("=== Test 07: Workflow complet ===")
        
        acte = self.env['etat_civil.acte'].create({
            'type_acte': 'naissance',
            'personne_principale_id': self.citoyen.id,
            'declarant_id': self.declarant.id,
            'date_acte': datetime.now().date(),
            'lieu_acte': 'Dakar',
            'date_declaration': datetime.now().date(),
            'registre_id': self.registre.id,
            'officier_id': self.officier.id
        })
        
        # Workflow complet
        self.assertEqual(acte.state, 'brouillon')
        
        acte.with_user(self.officier).action_valider()
        self.assertEqual(acte.state, 'valide')
        
        acte.with_user(self.officier).action_transcrire()
        self.assertEqual(acte.state, 'transcrit')
        
        _logger.info(f"Workflow complet validé: brouillon → valide → transcrit")

    def test_08_mentions_et_delivrances(self):
        """Test des relations avec mentions et délivrances"""
        _logger.info("=== Test 08: Relations mentions et délivrances ===")
        
        acte = self.env['etat_civil.acte'].create({
            'type_acte': 'naissance',
            'personne_principale_id': self.citoyen.id,
            'declarant_id': self.declarant.id,
            'date_acte': datetime.now().date(),
            'lieu_acte': 'Dakar',
            'date_declaration': datetime.now().date(),
            'registre_id': self.registre.id,
            'officier_id': self.officier.id
        })
        
        # Valider l'acte
        acte.with_user(self.officier).action_valider()
        
        # Créer une mention
        mention = self.env['etat_civil.mention'].create({
            'acte_id': acte.id,
            'type_mention': 'mariage',
            'date_mention': datetime.now().date(),
            'contenu': 'Marié le 01/01/2024',
            'agent_id': self.officier.id
        })
        
        # Créer une délivrance
        delivrance = self.env['etat_civil.delivrance'].create({
            'acte_id': acte.id,
            'type_delivrance': 'extrait',
            'demandeur_id': self.citoyen.id,
            'qualite_demandeur': 'interesse',
            'motif_demande': 'Démarches administratives'
        })
        
        # Vérifications
        self.assertEqual(acte.nb_mentions, 1, "Le nombre de mentions doit être 1")
        self.assertEqual(acte.nb_delivrances, 1, "Le nombre de délivrances doit être 1")
        
        _logger.info(f"Relations validées - Mentions: {acte.nb_mentions}, Délivrances: {acte.nb_delivrances}")

    def test_09_performance_creation_masse(self):
        """Test de performance pour création en masse"""
        _logger.info("=== Test 09: Performance création en masse ===")
        
        import time
        start_time = time.time()
        
        # Créer 50 actes
        actes = []
        for i in range(50):
            acte = self.env['etat_civil.acte'].create({
                'type_acte': 'naissance',
                'personne_principale_id': self.citoyen.id,
                'declarant_id': self.declarant.id,
                'date_acte': datetime.now().date(),
                'lieu_acte': f'Lieu {i}',
                'date_declaration': datetime.now().date(),
                'registre_id': self.registre.id,
                'officier_id': self.officier.id
            })
            actes.append(acte)
        
        end_time = time.time()
        duration = end_time - start_time
        
        # Vérifications
        self.assertEqual(len(actes), 50, "50 actes doivent être créés")
        self.assertLess(duration, 10, "La création doit prendre moins de 10 secondes")
        
        _logger.info(f"Performance validée: 50 actes créés en {duration:.2f} secondes")

    def test_10_integration_registre(self):
        """Test d'intégration avec le registre"""
        _logger.info("=== Test 10: Intégration registre ===")
        
        # État initial du registre
        initial_count = self.registre.nb_actes
        initial_numero = self.registre.numero_courant
        
        # Créer un acte
        acte = self.env['etat_civil.acte'].create({
            'type_acte': 'naissance',
            'personne_principale_id': self.citoyen.id,
            'declarant_id': self.declarant.id,
            'date_acte': datetime.now().date(),
            'lieu_acte': 'Dakar',
            'date_declaration': datetime.now().date(),
            'registre_id': self.registre.id,
            'officier_id': self.officier.id
        })
        
        # Valider l'acte
        acte.with_user(self.officier).action_valider()
        
        # Vérifications
        self.assertEqual(self.registre.nb_actes, initial_count + 1, "Le nombre d'actes doit augmenter")
        self.assertEqual(self.registre.nb_actes_valides, 1, "Le nombre d'actes validés doit être 1")
        self.assertEqual(self.registre.numero_courant, initial_numero + 1, "Le numéro courant doit augmenter")
        
        _logger.info(f"Intégration registre validée - Actes: {self.registre.nb_actes}, Validés: {self.registre.nb_actes_valides}")

    def tearDown(self):
        """Nettoyage après les tests"""
        super().tearDown()
        _logger.info("=== Fin des tests etat_civil.acte ===")