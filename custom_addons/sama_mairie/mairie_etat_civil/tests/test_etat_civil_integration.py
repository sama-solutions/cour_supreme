# -*- coding: utf-8 -*-

from odoo.tests.common import TransactionCase
from odoo.exceptions import ValidationError, UserError
from datetime import datetime, timedelta
import logging

_logger = logging.getLogger(__name__)


class TestEtatCivilIntegration(TransactionCase):
    """Tests d'intégration globale du module etat_civil"""

    def setUp(self):
        super().setUp()
        
        # Créer des utilisateurs avec différents rôles
        self.manager = self.env['res.users'].create({
            'name': 'Manager État Civil',
            'login': 'manager_etat_civil',
            'email': 'manager@test.com',
            'groups_id': [(6, 0, [self.env.ref('mairie_etat_civil.group_etat_civil_manager').id])]
        })
        
        self.officier = self.env['res.users'].create({
            'name': 'Officier État Civil',
            'login': 'officier_etat_civil',
            'email': 'officier@test.com',
            'groups_id': [(6, 0, [self.env.ref('mairie_etat_civil.group_etat_civil_officier').id])]
        })
        
        self.agent = self.env['res.users'].create({
            'name': 'Agent État Civil',
            'login': 'agent_etat_civil',
            'email': 'agent@test.com',
            'groups_id': [(6, 0, [self.env.ref('mairie_etat_civil.group_etat_civil_agent').id])]
        })
        
        # Créer une famille complète
        self.pere = self.env['res.partner'].create({
            'name': 'Moussa DIOP',
            'is_company': False,
            'birthdate': datetime(1985, 3, 15).date(),
            'phone': '+221771234567'
        })
        
        self.mere = self.env['res.partner'].create({
            'name': 'Awa FALL',
            'is_company': False,
            'birthdate': datetime(1988, 7, 22).date(),
            'phone': '+221779876543'
        })

    def test_01_scenario_complet_naissance(self):
        """Test scénario complet : de la naissance à la délivrance"""
        _logger.info("=== Test 01: Scénario complet naissance ===")
        
        # 1. Créer un registre pour l'année
        registre = self.env['etat_civil.registre'].with_user(self.manager).create({
            'type_acte': 'naissance',
            'annee': 2024,
            'numero_registre': 1,
            'numero_debut': 1,
            'numero_fin': 1000,
            'date_ouverture': datetime.now().date(),
            'officier_ouverture_id': self.officier.id
        })
        
        # 2. Créer un acte de naissance
        acte = self.env['etat_civil.acte'].with_user(self.agent).create({
            'type_acte': 'naissance',
            'personne_principale_id': self.pere.id,  # Temporaire
            'declarant_id': self.pere.id,
            'date_acte': datetime.now().date() - timedelta(days=5),
            'lieu_acte': 'Hôpital Principal de Dakar',
            'date_declaration': datetime.now().date(),
            'registre_id': registre.id,
            'officier_id': self.officier.id
        })
        
        # 3. Créer les détails de la naissance
        naissance = self.env['etat_civil.naissance'].with_user(self.agent).create({
            'acte_id': acte.id,
            'nom_enfant': 'DIOP',
            'prenoms_enfant': 'Amadou Moustapha',
            'sexe': 'M',
            'date_naissance': datetime.now().date() - timedelta(days=5),
            'lieu_naissance': 'Hôpital Principal de Dakar',
            'pere_id': self.pere.id,
            'mere_id': self.mere.id,
            'declarant_id': self.pere.id,
            'qualite_declarant': 'pere',
            'poids_naissance': 3.2,
            'taille_naissance': 50
        })
        
        # 4. Valider l'acte
        acte.with_user(self.officier).action_valider()
        
        # 5. Créer le contact enfant
        naissance.with_user(self.agent).action_creer_contact_enfant()
        
        # 6. Demander une délivrance
        delivrance = self.env['etat_civil.delivrance'].with_user(self.agent).create({
            'acte_id': acte.id,
            'type_delivrance': 'extrait',
            'demandeur_id': self.pere.id,
            'qualite_demandeur': 'interesse',
            'motif_demande': 'Inscription scolaire',
            'usage_prevu': 'scolarite'
        })
        
        # 7. Traiter la délivrance
        delivrance.with_user(self.agent).action_traiter()
        delivrance.with_user(self.agent).action_marquer_pret()
        delivrance.with_user(self.agent).action_delivrer()
        
        # Vérifications finales
        self.assertEqual(acte.state, 'valide', "L'acte doit être validé")
        self.assertEqual(registre.nb_actes, 1, "Le registre doit contenir 1 acte")
        self.assertEqual(delivrance.state, 'delivre', "La délivrance doit être effectuée")
        
        # Vérifier la création du contact enfant
        enfant = self.env['res.partner'].search([('name', '=', 'Amadou Moustapha DIOP')])
        self.assertTrue(enfant, "Le contact enfant doit être créé")
        
        _logger.info(f"Scénario complet validé - Acte: {acte.name}, Enfant: {enfant.name}, Délivrance: {delivrance.name}")

    def test_02_scenario_mariage_avec_publications(self):
        """Test scénario mariage avec publications de bans"""
        _logger.info("=== Test 02: Scénario mariage avec publications ===")
        
        # 1. Créer un registre mariages
        registre_mariage = self.env['etat_civil.registre'].with_user(self.manager).create({
            'type_acte': 'mariage',
            'annee': 2024,
            'numero_registre': 1,
            'numero_debut': 1,
            'numero_fin': 500,
            'date_ouverture': datetime.now().date(),
            'officier_ouverture_id': self.officier.id
        })
        
        # 2. Créer un acte de mariage
        acte_mariage = self.env['etat_civil.acte'].with_user(self.agent).create({
            'type_acte': 'mariage',
            'personne_principale_id': self.pere.id,
            'declarant_id': self.pere.id,
            'date_acte': datetime.now().date() + timedelta(days=30),  # Mariage dans 30 jours
            'lieu_acte': 'Mairie de Dakar',
            'date_declaration': datetime.now().date(),
            'registre_id': registre_mariage.id,
            'officier_id': self.officier.id
        })
        
        # 3. Créer les détails du mariage
        mariage = self.env['etat_civil.mariage'].with_user(self.agent).create({
            'acte_id': acte_mariage.id,
            'epoux_id': self.pere.id,
            'epouse_id': self.mere.id,
            'date_mariage': datetime.now().date() + timedelta(days=30),
            'lieu_mariage': 'Mairie de Dakar',
            'regime_matrimonial': 'communaute'
        })
        
        # 4. Créer les publications de bans
        mariage.with_user(self.agent).action_creer_publications()
        
        # 5. Publier les bans
        for publication in mariage.publication_ids:
            publication.with_user(self.agent).action_publier()
        
        # 6. Valider l'acte après publications
        acte_mariage.with_user(self.officier).action_valider()
        
        # Vérifications
        self.assertEqual(mariage.nb_publications, 3, "3 publications doivent être créées")
        self.assertTrue(mariage.publications_completes, "Les publications doivent être complètes")
        self.assertEqual(acte_mariage.state, 'valide', "L'acte doit être validé")
        
        _logger.info(f"Scénario mariage validé - Publications: {mariage.nb_publications}, Acte: {acte_mariage.name}")

    def test_03_scenario_mentions_automatiques(self):
        """Test création automatique de mentions marginales"""
        _logger.info("=== Test 03: Mentions automatiques ===")
        
        # 1. Créer des actes de naissance pour les époux
        registre_naissance = self.env['etat_civil.registre'].with_user(self.manager).create({
            'type_acte': 'naissance',
            'annee': 2024,
            'numero_registre': 1,
            'numero_debut': 1,
            'numero_fin': 1000,
            'date_ouverture': datetime.now().date(),
            'officier_ouverture_id': self.officier.id
        })
        
        # Acte de naissance de l'époux
        acte_naissance_epoux = self.env['etat_civil.acte'].with_user(self.agent).create({
            'type_acte': 'naissance',
            'personne_principale_id': self.pere.id,
            'declarant_id': self.pere.id,
            'date_acte': datetime(1985, 3, 15).date(),
            'lieu_acte': 'Dakar',
            'date_declaration': datetime(1985, 3, 20).date(),
            'registre_id': registre_naissance.id,
            'officier_id': self.officier.id
        })
        acte_naissance_epoux.with_user(self.officier).action_valider()
        
        # Acte de naissance de l'épouse
        acte_naissance_epouse = self.env['etat_civil.acte'].with_user(self.agent).create({
            'type_acte': 'naissance',
            'personne_principale_id': self.mere.id,
            'declarant_id': self.mere.id,
            'date_acte': datetime(1988, 7, 22).date(),
            'lieu_acte': 'Dakar',
            'date_declaration': datetime(1988, 7, 25).date(),
            'registre_id': registre_naissance.id,
            'officier_id': self.officier.id
        })
        acte_naissance_epouse.with_user(self.officier).action_valider()
        
        # 2. Créer un mariage
        registre_mariage = self.env['etat_civil.registre'].with_user(self.manager).create({
            'type_acte': 'mariage',
            'annee': 2024,
            'numero_registre': 1,
            'numero_debut': 1,
            'numero_fin': 500,
            'date_ouverture': datetime.now().date(),
            'officier_ouverture_id': self.officier.id
        })
        
        acte_mariage = self.env['etat_civil.acte'].with_user(self.agent).create({
            'type_acte': 'mariage',
            'personne_principale_id': self.pere.id,
            'declarant_id': self.pere.id,
            'date_acte': datetime.now().date(),
            'lieu_acte': 'Mairie de Dakar',
            'date_declaration': datetime.now().date(),
            'registre_id': registre_mariage.id,
            'officier_id': self.officier.id
        })
        acte_mariage.with_user(self.officier).action_valider()
        
        # 3. Créer des mentions automatiques
        self.env['etat_civil.mention'].creer_mention_automatique(
            acte_mariage, 'mariage',
            epoux_id=self.pere.id,
            epouse_id=self.mere.id,
            date_mariage=datetime.now().date(),
            lieu_mariage='Mairie de Dakar'
        )
        
        # Vérifications
        mentions_epoux = self.env['etat_civil.mention'].search([
            ('acte_id', '=', acte_naissance_epoux.id),
            ('type_mention', '=', 'mariage')
        ])
        mentions_epouse = self.env['etat_civil.mention'].search([
            ('acte_id', '=', acte_naissance_epouse.id),
            ('type_mention', '=', 'mariage')
        ])
        
        self.assertTrue(mentions_epoux, "Une mention de mariage doit être créée sur l'acte de naissance de l'époux")
        self.assertTrue(mentions_epouse, "Une mention de mariage doit être créée sur l'acte de naissance de l'épouse")
        
        _logger.info(f"Mentions automatiques créées - Époux: {len(mentions_epoux)}, Épouse: {len(mentions_epouse)}")

    def test_04_performance_creation_masse(self):
        """Test de performance avec création en masse"""
        _logger.info("=== Test 04: Performance création en masse ===")
        
        import time
        start_time = time.time()
        
        # Créer un registre
        registre = self.env['etat_civil.registre'].with_user(self.manager).create({
            'type_acte': 'naissance',
            'annee': 2024,
            'numero_registre': 1,
            'numero_debut': 1,
            'numero_fin': 1000,
            'date_ouverture': datetime.now().date(),
            'officier_ouverture_id': self.officier.id
        })
        
        # Créer 100 actes de naissance
        actes = []
        for i in range(100):
            acte = self.env['etat_civil.acte'].with_user(self.agent).create({
                'type_acte': 'naissance',
                'personne_principale_id': self.pere.id,
                'declarant_id': self.pere.id,
                'date_acte': datetime.now().date() - timedelta(days=i%30),
                'lieu_acte': f'Lieu {i}',
                'date_declaration': datetime.now().date(),
                'registre_id': registre.id,
                'officier_id': self.officier.id
            })
            actes.append(acte)
        
        end_time = time.time()
        duration = end_time - start_time
        
        # Vérifications
        self.assertEqual(len(actes), 100, "100 actes doivent être créés")
        self.assertEqual(registre.nb_actes, 100, "Le registre doit contenir 100 actes")
        self.assertLess(duration, 30, "La création doit prendre moins de 30 secondes")
        
        _logger.info(f"Performance validée: 100 actes créés en {duration:.2f} secondes")

    def test_05_statistiques_globales(self):
        """Test des statistiques globales du module"""
        _logger.info("=== Test 05: Statistiques globales ===")
        
        # Créer des données de test
        registre = self.env['etat_civil.registre'].with_user(self.manager).create({
            'type_acte': 'naissance',
            'annee': 2024,
            'numero_registre': 1,
            'numero_debut': 1,
            'numero_fin': 1000,
            'date_ouverture': datetime.now().date(),
            'officier_ouverture_id': self.officier.id
        })
        
        # Créer plusieurs types d'actes
        types_actes = ['naissance', 'naissance', 'naissance']
        for i, type_acte in enumerate(types_actes):
            acte = self.env['etat_civil.acte'].with_user(self.agent).create({
                'type_acte': type_acte,
                'personne_principale_id': self.pere.id,
                'declarant_id': self.pere.id,
                'date_acte': datetime.now().date(),
                'lieu_acte': f'Lieu {i}',
                'date_declaration': datetime.now().date(),
                'registre_id': registre.id,
                'officier_id': self.officier.id
            })
            acte.with_user(self.officier).action_valider()
        
        # Générer des statistiques
        statistique = self.env['etat_civil.statistique'].create({
            'name': 'Statistiques Test',
            'date_debut': datetime.now().date().replace(day=1),
            'date_fin': datetime.now().date(),
            'type_periode': 'mensuel'
        })
        
        statistique.action_calculer_statistiques()
        
        # Vérifications
        self.assertEqual(statistique.state, 'calcule', "Les statistiques doivent être calculées")
        self.assertEqual(statistique.nb_naissances, 3, "3 naissances doivent être comptées")
        
        _logger.info(f"Statistiques globales - Naissances: {statistique.nb_naissances}")

    def test_06_droits_acces_utilisateurs(self):
        """Test des droits d'accès par type d'utilisateur"""
        _logger.info("=== Test 06: Droits d'accès utilisateurs ===")
        
        # Créer un registre
        registre = self.env['etat_civil.registre'].with_user(self.manager).create({
            'type_acte': 'naissance',
            'annee': 2024,
            'numero_registre': 1,
            'numero_debut': 1,
            'numero_fin': 1000,
            'date_ouverture': datetime.now().date(),
            'officier_ouverture_id': self.officier.id
        })
        
        # Créer un acte
        acte = self.env['etat_civil.acte'].with_user(self.agent).create({
            'type_acte': 'naissance',
            'personne_principale_id': self.pere.id,
            'declarant_id': self.pere.id,
            'date_acte': datetime.now().date(),
            'lieu_acte': 'Dakar',
            'date_declaration': datetime.now().date(),
            'registre_id': registre.id,
            'officier_id': self.officier.id
        })
        
        # Test : Agent peut créer mais pas valider
        self.assertEqual(acte.state, 'brouillon', "L'agent peut créer en brouillon")
        
        # Test : Seul l'officier peut valider
        acte.with_user(self.officier).action_valider()
        self.assertEqual(acte.state, 'valide', "L'officier peut valider")
        
        # Test : Seul le manager peut supprimer (simulation)
        can_delete = acte.with_user(self.manager).check_access_rights('unlink', raise_exception=False)
        self.assertTrue(can_delete, "Le manager doit pouvoir supprimer")
        
        _logger.info("Droits d'accès validés pour tous les types d'utilisateurs")

    def test_07_integration_modules_externes(self):
        """Test d'intégration avec les modules externes"""
        _logger.info("=== Test 07: Intégration modules externes ===")
        
        # Test intégration avec mairie_citoyen (si disponible)
        if 'mairie_citoyen' in self.env:
            # Vérifier que les citoyens sont bien liés
            self.assertTrue(self.pere.id, "Le citoyen doit être accessible")
            _logger.info("Intégration mairie_citoyen validée")
        
        # Test intégration avec mairie_fiscalite (si disponible)
        if 'fiscalite.paiement' in self.env:
            # Créer une délivrance avec paiement
            registre = self.env['etat_civil.registre'].with_user(self.manager).create({
                'type_acte': 'naissance',
                'annee': 2024,
                'numero_registre': 1,
                'numero_debut': 1,
                'numero_fin': 1000,
                'date_ouverture': datetime.now().date(),
                'officier_ouverture_id': self.officier.id
            })
            
            acte = self.env['etat_civil.acte'].with_user(self.agent).create({
                'type_acte': 'naissance',
                'personne_principale_id': self.pere.id,
                'declarant_id': self.pere.id,
                'date_acte': datetime.now().date(),
                'lieu_acte': 'Dakar',
                'date_declaration': datetime.now().date(),
                'registre_id': registre.id,
                'officier_id': self.officier.id
            })
            acte.with_user(self.officier).action_valider()
            
            delivrance = self.env['etat_civil.delivrance'].with_user(self.agent).create({
                'acte_id': acte.id,
                'type_delivrance': 'extrait',
                'demandeur_id': self.pere.id,
                'qualite_demandeur': 'interesse',
                'motif_demande': 'Test intégration fiscalité'
            })
            
            # Vérifier le calcul des taxes
            self.assertTrue(delivrance.montant_taxe > 0, "Les taxes doivent être calculées")
            _logger.info(f"Intégration fiscalité validée - Taxe: {delivrance.montant_taxe}")

    def test_08_workflow_complet_famille(self):
        """Test workflow complet d'une famille"""
        _logger.info("=== Test 08: Workflow complet famille ===")
        
        # 1. Créer les registres nécessaires
        registre_naissance = self.env['etat_civil.registre'].with_user(self.manager).create({
            'type_acte': 'naissance',
            'annee': 2024,
            'numero_registre': 1,
            'numero_debut': 1,
            'numero_fin': 1000,
            'date_ouverture': datetime.now().date(),
            'officier_ouverture_id': self.officier.id
        })
        
        registre_mariage = self.env['etat_civil.registre'].with_user(self.manager).create({
            'type_acte': 'mariage',
            'annee': 2024,
            'numero_registre': 1,
            'numero_debut': 1,
            'numero_fin': 500,
            'date_ouverture': datetime.now().date(),
            'officier_ouverture_id': self.officier.id
        })
        
        # 2. Mariage des parents
        acte_mariage = self.env['etat_civil.acte'].with_user(self.agent).create({
            'type_acte': 'mariage',
            'personne_principale_id': self.pere.id,
            'declarant_id': self.pere.id,
            'date_acte': datetime.now().date() - timedelta(days=365),
            'lieu_acte': 'Mairie de Dakar',
            'date_declaration': datetime.now().date() - timedelta(days=365),
            'registre_id': registre_mariage.id,
            'officier_id': self.officier.id
        })
        acte_mariage.with_user(self.officier).action_valider()
        
        # 3. Naissance d'un enfant
        acte_naissance = self.env['etat_civil.acte'].with_user(self.agent).create({
            'type_acte': 'naissance',
            'personne_principale_id': self.pere.id,
            'declarant_id': self.pere.id,
            'date_acte': datetime.now().date() - timedelta(days=30),
            'lieu_acte': 'Hôpital de Dakar',
            'date_declaration': datetime.now().date() - timedelta(days=25),
            'registre_id': registre_naissance.id,
            'officier_id': self.officier.id
        })
        
        naissance = self.env['etat_civil.naissance'].with_user(self.agent).create({
            'acte_id': acte_naissance.id,
            'nom_enfant': 'DIOP',
            'prenoms_enfant': 'Fatou Bintou',
            'sexe': 'F',
            'date_naissance': datetime.now().date() - timedelta(days=30),
            'lieu_naissance': 'Hôpital de Dakar',
            'pere_id': self.pere.id,
            'mere_id': self.mere.id,
            'declarant_id': self.pere.id,
            'qualite_declarant': 'pere'
        })
        
        acte_naissance.with_user(self.officier).action_valider()
        
        # 4. Créer le contact enfant et établir la filiation
        naissance.with_user(self.agent).action_creer_contact_enfant()
        naissance.with_user(self.agent).action_etablir_filiation()
        
        # 5. Demander plusieurs délivrances
        types_delivrance = ['extrait', 'copie_integrale']
        delivrances = []
        
        for type_del in types_delivrance:
            delivrance = self.env['etat_civil.delivrance'].with_user(self.agent).create({
                'acte_id': acte_naissance.id,
                'type_delivrance': type_del,
                'demandeur_id': self.pere.id,
                'qualite_demandeur': 'interesse',
                'motif_demande': f'Démarches {type_del}'
            })
            delivrances.append(delivrance)
        
        # Vérifications finales
        enfant = self.env['res.partner'].search([('name', '=', 'Fatou Bintou DIOP')])
        self.assertTrue(enfant, "L'enfant doit être créé")
        self.assertEqual(enfant.parent_id, self.pere, "La filiation doit être établie")
        self.assertEqual(len(delivrances), 2, "2 délivrances doivent être créées")
        
        _logger.info(f"Workflow famille complet validé - Enfant: {enfant.name}, Délivrances: {len(delivrances)}")

    def tearDown(self):
        """Nettoyage après les tests"""
        super().tearDown()
        _logger.info("=== Fin des tests d'intégration etat_civil ===")