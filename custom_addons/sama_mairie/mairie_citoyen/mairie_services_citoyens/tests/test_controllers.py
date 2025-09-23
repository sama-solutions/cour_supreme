# -*- coding: utf-8 -*-

from odoo.tests.common import HttpCase
from odoo.tests import tagged


@tagged('post_install', '-at_install')
class TestServicesCitoyensControllers(HttpCase):
    """Tests pour les contrôleurs du module Services Citoyens
    
    Conformité Odoo 18 CE:
    - Tests HTTP avec HttpCase (standard Odoo)
    - Pas de dépendance website (optionnelle en CE)
    - Tests des routes portal (inclus dans base)
    """

    def setUp(self):
        super().setUp()
        
        # Créer un utilisateur portal pour les tests
        self.portal_user = self.env['res.users'].create({
            'name': 'Portal User Test',
            'login': 'portal_test',
            'email': 'portal@test.com',
            'groups_id': [(6, 0, [self.env.ref('base.group_portal').id])],
        })
        
        # Créer un partenaire associé
        self.portal_partner = self.portal_user.partner_id
        
        # Créer des types de service
        self.service_type = self.env['mairie.services_citoyens.item'].create({
            'name': 'Attestation Test',
            'description': 'Service de test',
            'sequence': 10,
        })
        
        # Créer une demande de test
        self.test_request = self.env['mairie.services_citoyens.request'].create({
            'partner_id': self.portal_partner.id,
            'type_id': self.service_type.id,
            'description': 'Demande de test',
            'state': 'submitted',
        })

    def test_portal_requests_access_anonymous(self):
        """Test d'accès anonyme aux demandes (doit rediriger vers login)"""
        response = self.url_open('/my/requests')
        
        # Doit rediriger vers la page de connexion
        self.assertEqual(response.status_code, 200)
        # Vérifier qu'on est sur la page de login
        self.assertIn('login', response.url.lower())

    def test_portal_requests_access_authenticated(self):
        """Test d'accès authentifié aux demandes"""
        # Se connecter en tant qu'utilisateur portal
        self.authenticate(self.portal_user.login, self.portal_user.login)
        
        response = self.url_open('/my/requests')
        self.assertEqual(response.status_code, 200)
        
        # Vérifier le contenu de la page
        content = response.content.decode('utf-8')
        self.assertIn('Mes Demandes', content)

    def test_portal_request_detail_access(self):
        """Test d'accès au détail d'une demande"""
        self.authenticate(self.portal_user.login, self.portal_user.login)
        
        response = self.url_open(f'/my/requests/{self.test_request.id}')
        self.assertEqual(response.status_code, 200)
        
        content = response.content.decode('utf-8')
        self.assertIn(self.test_request.name, content)
        self.assertIn(self.test_request.description, content)

    def test_portal_request_detail_wrong_user(self):
        """Test d'accès à une demande d'un autre utilisateur"""
        # Créer un autre utilisateur
        other_user = self.env['res.users'].create({
            'name': 'Other User',
            'login': 'other_test',
            'email': 'other@test.com',
            'groups_id': [(6, 0, [self.env.ref('base.group_portal').id])],
        })
        
        # Se connecter avec l'autre utilisateur
        self.authenticate(other_user.login, other_user.login)
        
        # Essayer d'accéder à la demande du premier utilisateur
        response = self.url_open(f'/my/requests/{self.test_request.id}')
        
        # Doit rediriger vers la liste des demandes
        self.assertEqual(response.status_code, 200)
        self.assertIn('/my/requests', response.url)

    def test_portal_request_create_get(self):
        """Test d'affichage du formulaire de création"""
        self.authenticate(self.portal_user.login, self.portal_user.login)
        
        response = self.url_open('/my/requests/new')
        self.assertEqual(response.status_code, 200)
        
        content = response.content.decode('utf-8')
        self.assertIn('Nouvelle Demande', content)
        self.assertIn(self.service_type.name, content)

    def test_portal_request_create_post(self):
        """Test de création d'une demande via POST"""
        self.authenticate(self.portal_user.login, self.portal_user.login)
        
        # Données du formulaire
        form_data = {
            'type_id': self.service_type.id,
            'description': 'Nouvelle demande via test',
        }
        
        response = self.url_open('/my/requests/new', data=form_data)
        
        # Doit rediriger vers le détail de la nouvelle demande
        self.assertEqual(response.status_code, 200)
        self.assertIn('/my/requests/', response.url)
        
        # Vérifier que la demande a été créée
        new_request = self.env['mairie.services_citoyens.request'].search([
            ('partner_id', '=', self.portal_partner.id),
            ('description', '=', 'Nouvelle demande via test'),
        ])
        self.assertEqual(len(new_request), 1)
        self.assertEqual(new_request.state, 'submitted')

    def test_portal_request_create_missing_data(self):
        """Test de création avec données manquantes"""
        self.authenticate(self.portal_user.login, self.portal_user.login)
        
        # Données incomplètes (sans type_id)
        form_data = {
            'description': 'Demande sans type',
        }
        
        response = self.url_open('/my/requests/new', data=form_data)
        
        # Doit rester sur le formulaire ou gérer l'erreur
        self.assertEqual(response.status_code, 200)

    def test_portal_requests_filtering(self):
        """Test du filtrage des demandes"""
        self.authenticate(self.portal_user.login, self.portal_user.login)
        
        # Créer une demande avec un état différent
        other_request = self.env['mairie.services_citoyens.request'].create({
            'partner_id': self.portal_partner.id,
            'type_id': self.service_type.id,
            'description': 'Autre demande',
            'state': 'done',
        })
        
        # Test de filtrage par état
        response = self.url_open('/my/requests?state=done')
        self.assertEqual(response.status_code, 200)
        
        content = response.content.decode('utf-8')
        self.assertIn(other_request.description, content)

    def test_portal_requests_sorting(self):
        """Test du tri des demandes"""
        self.authenticate(self.portal_user.login, self.portal_user.login)
        
        # Test de tri par date
        response = self.url_open('/my/requests?sortby=date')
        self.assertEqual(response.status_code, 200)
        
        # Test de tri par référence
        response = self.url_open('/my/requests?sortby=name')
        self.assertEqual(response.status_code, 200)

    def test_portal_requests_pagination(self):
        """Test de la pagination"""
        self.authenticate(self.portal_user.login, self.portal_user.login)
        
        # Créer plusieurs demandes pour tester la pagination
        for i in range(15):
            self.env['mairie.services_citoyens.request'].create({
                'partner_id': self.portal_partner.id,
                'type_id': self.service_type.id,
                'description': f'Demande {i}',
            })
        
        # Test de la première page
        response = self.url_open('/my/requests')
        self.assertEqual(response.status_code, 200)
        
        # Test de la deuxième page
        response = self.url_open('/my/requests/page/2')
        self.assertEqual(response.status_code, 200)

    def test_portal_home_counter(self):
        """Test du compteur sur la page d'accueil du portal"""
        self.authenticate(self.portal_user.login, self.portal_user.login)
        
        response = self.url_open('/my')
        self.assertEqual(response.status_code, 200)
        
        # Vérifier que le compteur de demandes est présent
        content = response.content.decode('utf-8')
        # Le compteur devrait afficher au moins 1 (notre demande de test)
        self.assertIn('1', content)

    def test_request_type_preselection(self):
        """Test de présélection du type de service"""
        self.authenticate(self.portal_user.login, self.portal_user.login)
        
        # Test avec type_code
        response = self.url_open('/my/requests/new?type_code=attestation_residence')
        self.assertEqual(response.status_code, 200)
        
        # Test avec type_id direct
        response = self.url_open(f'/my/requests/new?type_id={self.service_type.id}')
        self.assertEqual(response.status_code, 200)

    def tearDown(self):
        """Nettoyage après les tests"""
        # Nettoyer les demandes de test
        self.env['mairie.services_citoyens.request'].search([
            ('partner_id', '=', self.portal_partner.id)
        ]).unlink()
        
        super().tearDown()