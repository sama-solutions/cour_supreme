# -*- coding: utf-8 -*-

from odoo.tests.common import TransactionCase
from odoo.exceptions import ValidationError, UserError
from datetime import datetime, timedelta
import logging

_logger = logging.getLogger(__name__)


class TestEtatCivilDelivrance(TransactionCase):
    """Tests pour le modèle etat_civil.delivrance"""

    def setUp(self):
        super().setUp()
        
        # Créer des utilisateurs
        self.agent = self.env['res.users'].create({
            'name': 'Agent Délivrance Test',
            'login': 'agent_delivrance_test',
            'email': 'agent.delivrance@test.com',
            'groups_id': [(6, 0, [self.env.ref('mairie_etat_civil.group_etat_civil_agent').id])]
        })
        
        self.officier = self.env['res.users'].create({
            'name': 'Officier Délivrance Test',
            'login': 'officier_delivrance_test',
            'email': 'officier.delivrance@test.com',
            'groups_id': [(6, 0, [self.env.ref('mairie_etat_civil.group_etat_civil_officier').id])]
        })
        
        # Créer des citoyens
        self.demandeur = self.env['res.partner'].create({
            'name': 'Amadou DIOP',
            'is_company': False,
            'phone': '+221771234567',
            'email': 'amadou.diop@test.com'
        })
        
        # Créer un registre et un acte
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
        
        self.acte = self.env['etat_civil.acte'].create({
            'type_acte': 'naissance',
            'personne_principale_id': self.demandeur.id,
            'declarant_id': self.demandeur.id,
            'date_acte': datetime.now().date(),
            'lieu_acte': 'Dakar',
            'date_declaration': datetime.now().date(),
            'registre_id': self.registre.id,
            'officier_id': self.officier.id,
            'state': 'valide'
        })

    def test_01_creation_delivrance(self):
        """Test création d'une délivrance"""
        _logger.info("=== Test 01: Création délivrance ===")
        
        delivrance = self.env['etat_civil.delivrance'].create({
            'acte_id': self.acte.id,
            'type_delivrance': 'extrait',
            'demandeur_id': self.demandeur.id,
            'qualite_demandeur': 'interesse',
            'motif_demande': 'Démarches administratives',
            'usage_prevu': 'passeport'
        })
        
        # Vérifications
        self.assertTrue(delivrance.name, "Le numéro de délivrance doit être généré")
        self.assertEqual(delivrance.state, 'demande', "L'état initial doit être 'demande'")
        self.assertTrue(delivrance.montant_taxe > 0, "Le montant de la taxe doit être calculé")
        
        _logger.info(f"Délivrance créée: {delivrance.name} - Montant: {delivrance.montant_taxe}")

    def test_02_calcul_montant_taxe(self):
        """Test calcul du montant de la taxe"""
        _logger.info("=== Test 02: Calcul montant taxe ===")
        
        # Test différents types de délivrance
        types_delivrance = [
            ('extrait', 500),
            ('copie_integrale', 1000),
            ('certificat', 300),
            ('attestation', 200)
        ]
        
        for type_del, montant_attendu in types_delivrance:
            delivrance = self.env['etat_civil.delivrance'].create({
                'acte_id': self.acte.id,
                'type_delivrance': type_del,
                'demandeur_id': self.demandeur.id,
                'qualite_demandeur': 'interesse',
                'motif_demande': 'Test',
                'priority': '0'  # Normal
            })
            
            self.assertEqual(delivrance.montant_taxe, montant_attendu, 
                           f"Le montant pour {type_del} doit être {montant_attendu}")
        
        _logger.info("Calculs de taxes validés")

    def test_03_priorite_urgence(self):
        """Test gestion des priorités et urgences"""
        _logger.info("=== Test 03: Priorités et urgences ===")
        
        # Délivrance urgente
        delivrance_urgente = self.env['etat_civil.delivrance'].create({
            'acte_id': self.acte.id,
            'type_delivrance': 'extrait',
            'demandeur_id': self.demandeur.id,
            'qualite_demandeur': 'interesse',
            'motif_demande': 'Urgence médicale',
            'priority': '1'  # Urgent
        })
        
        # Délivrance très urgente
        delivrance_tres_urgente = self.env['etat_civil.delivrance'].create({
            'acte_id': self.acte.id,
            'type_delivrance': 'extrait',
            'demandeur_id': self.demandeur.id,
            'qualite_demandeur': 'interesse',
            'motif_demande': 'Urgence vitale',
            'priority': '2'  # Très urgent
        })
        
        # Vérifications des majorations
        self.assertEqual(delivrance_urgente.montant_taxe, 750, "Majoration 50% pour urgent")
        self.assertEqual(delivrance_tres_urgente.montant_taxe, 1000, "Majoration 100% pour très urgent")
        
        _logger.info(f"Majorations validées - Urgent: {delivrance_urgente.montant_taxe}, Très urgent: {delivrance_tres_urgente.montant_taxe}")

    def test_04_workflow_traitement(self):
        """Test du workflow de traitement"""
        _logger.info("=== Test 04: Workflow traitement ===")
        
        delivrance = self.env['etat_civil.delivrance'].create({
            'acte_id': self.acte.id,
            'type_delivrance': 'extrait',
            'demandeur_id': self.demandeur.id,
            'qualite_demandeur': 'interesse',
            'motif_demande': 'Test workflow'
        })
        
        # Workflow complet
        self.assertEqual(delivrance.state, 'demande')
        
        # Traiter
        delivrance.with_user(self.agent).action_traiter()
        self.assertEqual(delivrance.state, 'en_cours')
        self.assertEqual(delivrance.agent_traitement_id, self.agent)
        
        # Marquer prêt
        delivrance.with_user(self.agent).action_marquer_pret()
        self.assertEqual(delivrance.state, 'pret')
        self.assertTrue(delivrance.date_delivrance)
        
        # Délivrer
        delivrance.with_user(self.agent).action_delivrer()
        self.assertEqual(delivrance.state, 'delivre')
        
        # Marquer retiré
        delivrance.with_user(self.agent).action_marquer_retire()
        self.assertEqual(delivrance.state, 'retire')
        self.assertTrue(delivrance.date_retrait)
        
        _logger.info(f"Workflow complet validé: demande → en_cours → pret → delivre → retire")

    def test_05_calcul_delais(self):
        """Test calcul des délais de traitement"""
        _logger.info("=== Test 05: Calcul délais ===")
        
        delivrance = self.env['etat_civil.delivrance'].create({
            'acte_id': self.acte.id,
            'type_delivrance': 'extrait',
            'demandeur_id': self.demandeur.id,
            'qualite_demandeur': 'interesse',
            'motif_demande': 'Test délais',
            'date_demande': datetime.now().date() - timedelta(days=3)
        })
        
        # Simuler traitement après 3 jours
        delivrance.write({
            'date_delivrance': datetime.now().date(),
            'state': 'delivre'
        })
        
        # Simuler retrait après 2 jours supplémentaires
        delivrance.write({
            'date_retrait': datetime.now().date() + timedelta(days=2),
            'state': 'retire'
        })
        
        # Vérifications
        self.assertEqual(delivrance.delai_traitement, 3, "Le délai de traitement doit être 3 jours")
        self.assertEqual(delivrance.delai_retrait, 2, "Le délai de retrait doit être 2 jours")
        
        _logger.info(f"Délais calculés - Traitement: {delivrance.delai_traitement}j, Retrait: {delivrance.delai_retrait}j")

    def test_06_gestion_paiement(self):
        """Test gestion des paiements"""
        _logger.info("=== Test 06: Gestion paiements ===")
        
        delivrance = self.env['etat_civil.delivrance'].create({
            'acte_id': self.acte.id,
            'type_delivrance': 'copie_integrale',
            'demandeur_id': self.demandeur.id,
            'qualite_demandeur': 'interesse',
            'motif_demande': 'Test paiement'
        })
        
        # Vérifier que le paiement n'est pas encore effectué
        self.assertFalse(delivrance.paiement_effectue, "Le paiement ne doit pas être effectué initialement")
        
        # Créer un paiement (simulation)
        delivrance.action_creer_paiement()
        
        # Vérifications
        self.assertTrue(delivrance.paiement_id, "Un paiement doit être créé")
        
        _logger.info(f"Paiement créé pour délivrance {delivrance.name}")

    def test_07_qualite_demandeur(self):
        """Test validation de la qualité du demandeur"""
        _logger.info("=== Test 07: Qualité demandeur ===")
        
        # Test demandeur intéressé (doit réussir)
        delivrance_interesse = self.env['etat_civil.delivrance'].create({
            'acte_id': self.acte.id,
            'type_delivrance': 'extrait',
            'demandeur_id': self.demandeur.id,
            'qualite_demandeur': 'interesse',
            'motif_demande': 'Test intéressé'
        })
        
        # Validation manuelle (normalement automatique)
        delivrance_interesse._check_qualite_demandeur()
        
        _logger.info("Validation qualité demandeur réussie")

    def test_08_date_validite(self):
        """Test calcul de la date de validité"""
        _logger.info("=== Test 08: Date de validité ===")
        
        delivrance = self.env['etat_civil.delivrance'].create({
            'acte_id': self.acte.id,
            'type_delivrance': 'extrait',
            'demandeur_id': self.demandeur.id,
            'qualite_demandeur': 'interesse',
            'motif_demande': 'Test validité',
            'duree_validite': 6  # 6 mois
        })
        
        # Simuler délivrance
        delivrance.write({
            'date_delivrance': datetime.now().date(),
            'state': 'delivre'
        })
        
        # Vérifications
        date_validite_attendue = datetime.now().date() + timedelta(days=6*30)
        self.assertEqual(delivrance.date_validite, date_validite_attendue, 
                        "La date de validité doit être calculée correctement")
        
        _logger.info(f"Date de validité calculée: {delivrance.date_validite}")

    def test_09_refus_delivrance(self):
        """Test refus d'une délivrance"""
        _logger.info("=== Test 09: Refus délivrance ===")
        
        delivrance = self.env['etat_civil.delivrance'].create({
            'acte_id': self.acte.id,
            'type_delivrance': 'extrait',
            'demandeur_id': self.demandeur.id,
            'qualite_demandeur': 'interesse',
            'motif_demande': 'Test refus'
        })
        
        # Refuser la délivrance
        delivrance.write({
            'state': 'refuse',
            'motif_refus': 'Documents insuffisants'
        })
        
        # Vérifications
        self.assertEqual(delivrance.state, 'refuse', "L'état doit être 'refuse'")
        self.assertTrue(delivrance.motif_refus, "Le motif de refus doit être renseigné")
        
        _logger.info(f"Délivrance refusée: {delivrance.motif_refus}")

    def test_10_statistiques_delivrances(self):
        """Test des statistiques des délivrances"""
        _logger.info("=== Test 10: Statistiques délivrances ===")
        
        # Créer plusieurs délivrances
        types_delivrance = ['extrait', 'copie_integrale', 'certificat']
        delivrances = []
        
        for i, type_del in enumerate(types_delivrance):
            delivrance = self.env['etat_civil.delivrance'].create({
                'acte_id': self.acte.id,
                'type_delivrance': type_del,
                'demandeur_id': self.demandeur.id,
                'qualite_demandeur': 'interesse',
                'motif_demande': f'Test stats {i}',
                'date_demande': datetime.now().date() - timedelta(days=i)
            })
            delivrances.append(delivrance)
        
        # Obtenir les statistiques
        date_debut = datetime.now().date() - timedelta(days=7)
        date_fin = datetime.now().date()
        stats = self.env['etat_civil.delivrance'].get_statistiques_delivrances(date_debut, date_fin)
        
        # Vérifications
        self.assertEqual(stats['total_demandes'], 3, "3 demandes doivent être comptées")
        self.assertIn('par_type', stats, "Les statistiques par type doivent être présentes")
        self.assertIn('recettes_totales', stats, "Les recettes totales doivent être calculées")
        
        _logger.info(f"Statistiques délivrances: {stats}")

    def tearDown(self):
        """Nettoyage après les tests"""
        super().tearDown()
        _logger.info("=== Fin des tests etat_civil.delivrance ===")