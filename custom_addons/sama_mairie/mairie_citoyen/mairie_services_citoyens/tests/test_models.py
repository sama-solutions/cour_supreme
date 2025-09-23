# -*- coding: utf-8 -*-

from odoo.tests.common import TransactionCase
from odoo.exceptions import ValidationError, UserError


class TestServicesCitoyensModels(TransactionCase):
    """Tests pour les modèles du module Services Citoyens
    
    Conformité Odoo 18 CE:
    - Utilise uniquement les dépendances CE: base, mail, contacts, portal
    - Pas de dépendance au module account (absent en CE)
    - Tests basés sur TransactionCase (standard Odoo)
    """

    def setUp(self):
        super().setUp()
        
        # Créer des données de test conformes CE
        self.partner = self.env['res.partner'].create({
            'name': 'Citoyen Test',
            'email': 'citoyen.test@example.com',
            'is_company': False,
        })
        
        # Créer un citoyen de test (si le modèle existe)
        try:
            self.citoyen = self.env['mairie.citoyen'].create({
                'name': 'Jean Dupont',
                'partner_id': self.partner.id,
            })
        except KeyError:
            # Le modèle mairie.citoyen n'existe pas encore
            self.citoyen = None
        
        # Créer un type de service
        self.service_type = self.env['mairie.services_citoyens.item'].create({
            'name': 'Test Attestation',
            'description': 'Attestation de test',
            'sequence': 10,
        })

    def test_service_item_creation(self):
        """Test de création d'un type de service"""
        item = self.env['mairie.services_citoyens.item'].create({
            'name': 'Certificat Test',
            'description': 'Description du certificat',
            'sequence': 20,
        })
        
        self.assertEqual(item.name, 'Certificat Test')
        self.assertEqual(item.sequence, 20)
        self.assertTrue(item.active)

    def test_service_item_ordering(self):
        """Test de l'ordre des types de service"""
        item1 = self.env['mairie.services_citoyens.item'].create({
            'name': 'Service A',
            'sequence': 30,
        })
        item2 = self.env['mairie.services_citoyens.item'].create({
            'name': 'Service B',
            'sequence': 10,
        })
        
        items = self.env['mairie.services_citoyens.item'].search([
            ('id', 'in', [item1.id, item2.id])
        ])
        
        # Vérifier l'ordre (sequence croissant)
        self.assertEqual(items[0].id, item2.id)  # sequence 10
        self.assertEqual(items[1].id, item1.id)  # sequence 30

    def test_request_creation(self):
        """Test de création d'une demande de service"""
        request = self.env['mairie.services_citoyens.request'].create({
            'partner_id': self.partner.id,
            'type_id': self.service_type.id,
            'description': 'Demande de test',
        })
        
        self.assertEqual(request.partner_id, self.partner)
        self.assertEqual(request.type_id, self.service_type)
        self.assertEqual(request.state, 'draft')
        self.assertTrue(request.name)  # Séquence automatique

    def test_request_sequence(self):
        """Test de la génération automatique de référence"""
        request1 = self.env['mairie.services_citoyens.request'].create({
            'partner_id': self.partner.id,
            'type_id': self.service_type.id,
            'description': 'Première demande',
        })
        
        request2 = self.env['mairie.services_citoyens.request'].create({
            'partner_id': self.partner.id,
            'type_id': self.service_type.id,
            'description': 'Deuxième demande',
        })
        
        self.assertNotEqual(request1.name, request2.name)
        self.assertTrue(request1.name)
        self.assertTrue(request2.name)

    def test_request_workflow(self):
        """Test du workflow des demandes"""
        request = self.env['mairie.services_citoyens.request'].create({
            'partner_id': self.partner.id,
            'type_id': self.service_type.id,
            'description': 'Test workflow',
        })
        
        # État initial
        self.assertEqual(request.state, 'draft')
        
        # Soumission
        request.action_submit()
        self.assertEqual(request.state, 'submitted')
        
        # Démarrage
        request.action_start()
        self.assertEqual(request.state, 'in_progress')
        
        # Finalisation
        request.action_done()
        self.assertEqual(request.state, 'done')

    def test_request_workflow_cancel(self):
        """Test d'annulation d'une demande"""
        request = self.env['mairie.services_citoyens.request'].create({
            'partner_id': self.partner.id,
            'type_id': self.service_type.id,
            'description': 'Test annulation',
        })
        
        # Annulation depuis draft
        request.action_cancel()
        self.assertEqual(request.state, 'cancel')

    def test_request_required_fields(self):
        """Test des champs obligatoires"""
        with self.assertRaises(ValidationError):
            # Partner obligatoire
            self.env['mairie.services_citoyens.request'].create({
                'type_id': self.service_type.id,
                'description': 'Sans partenaire',
            })
        
        with self.assertRaises(ValidationError):
            # Type obligatoire
            self.env['mairie.services_citoyens.request'].create({
                'partner_id': self.partner.id,
                'description': 'Sans type',
            })

    def test_request_mail_tracking(self):
        """Test du suivi par mail (héritage mail.thread)"""
        request = self.env['mairie.services_citoyens.request'].create({
            'partner_id': self.partner.id,
            'type_id': self.service_type.id,
            'description': 'Test tracking',
        })
        
        # Vérifier que l'objet hérite bien de mail.thread
        self.assertTrue(hasattr(request, 'message_post'))
        self.assertTrue(hasattr(request, 'message_ids'))
        
        # Test de changement d'état avec tracking
        initial_messages = len(request.message_ids)
        request.action_submit()
        
        # Un message devrait être créé pour le changement d'état
        self.assertGreater(len(request.message_ids), initial_messages)

    def test_request_search_and_filter(self):
        """Test de recherche et filtrage des demandes"""
        # Créer plusieurs demandes
        request1 = self.env['mairie.services_citoyens.request'].create({
            'partner_id': self.partner.id,
            'type_id': self.service_type.id,
            'description': 'Première demande',
            'state': 'draft',
        })
        
        request2 = self.env['mairie.services_citoyens.request'].create({
            'partner_id': self.partner.id,
            'type_id': self.service_type.id,
            'description': 'Deuxième demande',
            'state': 'submitted',
        })
        
        # Test de recherche par partenaire
        partner_requests = self.env['mairie.services_citoyens.request'].search([
            ('partner_id', '=', self.partner.id)
        ])
        self.assertIn(request1, partner_requests)
        self.assertIn(request2, partner_requests)
        
        # Test de recherche par état
        draft_requests = self.env['mairie.services_citoyens.request'].search([
            ('state', '=', 'draft')
        ])
        self.assertIn(request1, draft_requests)
        self.assertNotIn(request2, draft_requests)

    def test_service_item_active_filter(self):
        """Test du filtrage des types de service actifs"""
        # Créer un service inactif
        inactive_service = self.env['mairie.services_citoyens.item'].create({
            'name': 'Service Inactif',
            'active': False,
        })
        
        # Recherche des services actifs uniquement
        active_services = self.env['mairie.services_citoyens.item'].search([
            ('active', '=', True)
        ])
        
        self.assertIn(self.service_type, active_services)
        self.assertNotIn(inactive_service, active_services)

    def tearDown(self):
        """Nettoyage après chaque test"""
        # Nettoyer les données de test
        self.env['mairie.services_citoyens.request'].search([
            ('partner_id', '=', self.partner.id)
        ]).unlink()
        
        super().tearDown()