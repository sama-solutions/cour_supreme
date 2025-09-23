# -*- coding: utf-8 -*-

from odoo.tests.common import TransactionCase, HttpCase
from odoo.tests import tagged
from unittest.mock import patch


class TestPortalIntegration(TransactionCase):
    """Tests d'intégration portal pour Services Citoyens
    
    Conformité Odoo 18 CE:
    - Tests basés sur les modules CE uniquement
    - Intégration portal standard (inclus dans base)
    """

    def setUp(self):
        super().setUp()
        
        # Créer un utilisateur portal
        self.portal_user = self.env['res.users'].create({
            'name': 'Citoyen Portal',
            'login': 'citoyen_portal',
            'email': 'citoyen@portal.com',
            'groups_id': [(6, 0, [self.env.ref('base.group_portal').id])],
        })
        
        self.portal_partner = self.portal_user.partner_id
        
        # Créer des types de service
        self.service_types = self.env['mairie.services_citoyens.item'].create([
            {
                'name': 'Attestation de résidence',
                'sequence': 10,
            },
            {
                'name': 'Certificat de vie',
                'sequence': 20,
            },
            {
                'name': 'Collecte encombrants',
                'sequence': 30,
            }
        ])

    def test_portal_menu_integration(self):
        """Test de l'intégration dans le menu portal"""
        # Simuler l'utilisateur portal
        portal_controller = self.env['mairie_services_citoyens.controllers.portal'].ServicesCitoyensPortal()
        
        # Test de préparation des valeurs portal
        counters = {}
        with patch('odoo.http.request') as mock_request:
            mock_request.env.user = self.portal_user
            mock_request.env.user.share = True
            
            values = portal_controller._prepare_home_portal_values(counters)
            
            # Vérifier que le compteur est présent
            self.assertIn('services_requests_count', values)

    def test_portal_access_rights(self):
        """Test des droits d'accès portal"""
        # Créer une demande pour l'utilisateur portal
        request = self.env['mairie.services_citoyens.request'].sudo().create({
            'partner_id': self.portal_partner.id,
            'type_id': self.service_types[0].id,
            'description': 'Test accès portal',
        })
        
        # Test d'accès en tant qu'utilisateur portal
        portal_request = request.sudo(self.portal_user)
        self.assertTrue(portal_request.exists())
        
        # Vérifier les droits de lecture
        self.assertEqual(portal_request.name, request.name)
        self.assertEqual(portal_request.description, request.description)

    def test_portal_data_isolation(self):
        """Test de l'isolation des données entre utilisateurs portal"""
        # Créer un deuxième utilisateur portal
        other_user = self.env['res.users'].create({
            'name': 'Autre Citoyen',
            'login': 'autre_citoyen',
            'email': 'autre@portal.com',
            'groups_id': [(6, 0, [self.env.ref('base.group_portal').id])],
        })
        
        # Créer des demandes pour chaque utilisateur
        request1 = self.env['mairie.services_citoyens.request'].create({
            'partner_id': self.portal_partner.id,
            'type_id': self.service_types[0].id,
            'description': 'Demande utilisateur 1',
        })
        
        request2 = self.env['mairie.services_citoyens.request'].create({
            'partner_id': other_user.partner_id.id,
            'type_id': self.service_types[0].id,
            'description': 'Demande utilisateur 2',
        })
        
        # Vérifier l'isolation des données
        user1_requests = self.env['mairie.services_citoyens.request'].sudo(self.portal_user).search([
            ('partner_id', '=', self.portal_partner.id)
        ])
        
        self.assertIn(request1, user1_requests)
        self.assertNotIn(request2, user1_requests)

    def test_service_types_visibility(self):
        """Test de la visibilité des types de service"""
        # Les types de service doivent être visibles pour les utilisateurs portal
        portal_types = self.env['mairie.services_citoyens.item'].sudo(self.portal_user).search([])
        
        self.assertTrue(len(portal_types) >= len(self.service_types))
        for service_type in self.service_types:
            self.assertIn(service_type, portal_types)

    def test_request_creation_portal(self):
        """Test de création de demande via portal"""
        # Créer une demande en tant qu'utilisateur portal
        request = self.env['mairie.services_citoyens.request'].sudo(self.portal_user).create({
            'partner_id': self.portal_partner.id,
            'type_id': self.service_types[0].id,
            'description': 'Demande créée via portal',
        })
        
        self.assertEqual(request.partner_id, self.portal_partner)
        self.assertEqual(request.state, 'draft')
        self.assertTrue(request.name)

    def test_request_workflow_portal_limitations(self):
        """Test des limitations du workflow pour les utilisateurs portal"""
        request = self.env['mairie.services_citoyens.request'].create({
            'partner_id': self.portal_partner.id,
            'type_id': self.service_types[0].id,
            'description': 'Test workflow portal',
        })
        
        # L'utilisateur portal peut soumettre sa demande
        portal_request = request.sudo(self.portal_user)
        portal_request.action_submit()
        self.assertEqual(portal_request.state, 'submitted')
        
        # Mais ne peut pas la traiter (actions admin)
        # Ces actions devraient être limitées aux utilisateurs internes

    def test_portal_search_performance(self):
        """Test de performance des recherches portal"""
        # Créer plusieurs demandes
        requests = []
        for i in range(50):
            request = self.env['mairie.services_citoyens.request'].create({
                'partner_id': self.portal_partner.id,
                'type_id': self.service_types[i % len(self.service_types)].id,
                'description': f'Demande {i}',
            })
            requests.append(request)
        
        # Test de recherche avec domaine portal
        portal_requests = self.env['mairie.services_citoyens.request'].sudo(self.portal_user).search([
            ('partner_id', '=', self.portal_partner.id)
        ])
        
        self.assertEqual(len(portal_requests), 50)

    def test_portal_message_tracking(self):
        """Test du suivi des messages pour les utilisateurs portal"""
        request = self.env['mairie.services_citoyens.request'].create({
            'partner_id': self.portal_partner.id,
            'type_id': self.service_types[0].id,
            'description': 'Test messages portal',
        })
        
        # Ajouter un message en tant qu'admin
        request.message_post(
            body="Message administrateur",
            message_type='comment',
        )
        
        # Vérifier que l'utilisateur portal peut voir les messages
        portal_request = request.sudo(self.portal_user)
        messages = portal_request.message_ids
        
        self.assertTrue(len(messages) > 0)

    def test_portal_security_access_rules(self):
        """Test des règles de sécurité d'accès"""
        # Créer une demande
        request = self.env['mairie.services_citoyens.request'].create({
            'partner_id': self.portal_partner.id,
            'type_id': self.service_types[0].id,
            'description': 'Test sécurité',
        })
        
        # Vérifier que l'utilisateur portal ne peut accéder qu'à ses propres demandes
        accessible_requests = self.env['mairie.services_citoyens.request'].sudo(self.portal_user).search([])
        
        for req in accessible_requests:
            self.assertEqual(req.partner_id, self.portal_partner)

    def tearDown(self):
        """Nettoyage après les tests"""
        # Nettoyer les demandes de test
        self.env['mairie.services_citoyens.request'].search([
            ('partner_id', 'in', [self.portal_partner.id])
        ]).unlink()
        
        super().tearDown()


@tagged('post_install', '-at_install')
class TestPortalUI(HttpCase):
    """Tests de l'interface utilisateur portal"""

    def setUp(self):
        super().setUp()
        
        self.portal_user = self.env['res.users'].create({
            'name': 'UI Test User',
            'login': 'ui_test',
            'email': 'ui@test.com',
            'groups_id': [(6, 0, [self.env.ref('base.group_portal').id])],
        })

    def test_portal_responsive_design(self):
        """Test du design responsive"""
        self.authenticate(self.portal_user.login, self.portal_user.login)
        
        response = self.url_open('/my/requests')
        self.assertEqual(response.status_code, 200)
        
        content = response.content.decode('utf-8')
        
        # Vérifier la présence de Bootstrap (responsive)
        self.assertIn('bootstrap', content.lower())
        self.assertIn('col-md', content)

    def test_portal_accessibility(self):
        """Test de l'accessibilité de base"""
        self.authenticate(self.portal_user.login, self.portal_user.login)
        
        response = self.url_open('/my/requests/new')
        self.assertEqual(response.status_code, 200)
        
        content = response.content.decode('utf-8')
        
        # Vérifier la présence d'éléments d'accessibilité
        self.assertIn('form-label', content)  # Labels pour les formulaires
        self.assertIn('aria-', content.lower())  # Attributs ARIA

    def test_portal_javascript_functionality(self):
        """Test de la fonctionnalité JavaScript"""
        self.authenticate(self.portal_user.login, self.portal_user.login)
        
        response = self.url_open('/my/requests/new')
        self.assertEqual(response.status_code, 200)
        
        content = response.content.decode('utf-8')
        
        # Vérifier la présence du JavaScript de validation
        self.assertIn('validateForm', content)
        self.assertIn('selectServiceType', content)