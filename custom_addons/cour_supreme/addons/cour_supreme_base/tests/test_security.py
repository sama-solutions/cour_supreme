# -*- coding: utf-8 -*-

from odoo.tests.common import TransactionCase
from odoo.exceptions import AccessError, ValidationError


class TestSecurity(TransactionCase):
    
    def setUp(self):
        super().setUp()
        self.User = self.env['res.users']
        self.Group = self.env['res.groups']
        self.Config = self.env['cour.supreme.config']
        self.Specialite = self.env['cour.supreme.specialite']
        self.Formation = self.env['cour.supreme.formation']
        self.AuditLog = self.env['cour.supreme.audit.log']
        
        # Récupérer les groupes de sécurité
        self.group_admin = self.env.ref('cour_supreme_base.group_cour_supreme_admin')
        self.group_premier_president = self.env.ref('cour_supreme_base.group_premier_president')
        self.group_magistrat = self.env.ref('cour_supreme_base.group_magistrat')
        self.group_greffier = self.env.ref('cour_supreme_base.group_greffier')
        self.group_greffier_chef = self.env.ref('cour_supreme_base.group_greffier_chef')
        
        # Créer des utilisateurs de test pour chaque rôle
        self.admin_user = self.User.create({
            'name': 'Admin Test',
            'login': 'admin_test',
            'email': 'admin@test.com',
            'grade': 'administrateur',
            'groups_id': [(6, 0, [self.group_admin.id])]
        })
        
        self.premier_president_user = self.User.create({
            'name': 'Premier Président Test',
            'login': 'premier_president_test',
            'email': 'premier@test.com',
            'grade': 'premier_president',
            'groups_id': [(6, 0, [self.group_premier_president.id])]
        })
        
        self.magistrat_user = self.User.create({
            'name': 'Magistrat Test',
            'login': 'magistrat_test',
            'email': 'magistrat@test.com',
            'grade': 'conseiller',
            'groups_id': [(6, 0, [self.group_magistrat.id])]
        })
        
        self.greffier_user = self.User.create({
            'name': 'Greffier Test',
            'login': 'greffier_test',
            'email': 'greffier@test.com',
            'grade': 'greffier',
            'groups_id': [(6, 0, [self.group_greffier.id])]
        })
        
        self.greffier_chef_user = self.User.create({
            'name': 'Greffier Chef Test',
            'login': 'greffier_chef_test',
            'email': 'greffier_chef@test.com',
            'grade': 'greffier_chef',
            'groups_id': [(6, 0, [self.group_greffier_chef.id])]
        })
    
    def test_config_access_admin(self):
        """Test d'accès à la configuration pour l'administrateur"""
        config = self.Config.sudo(self.admin_user).create({
            'key': 'test.admin.config',
            'value': 'test_value',
            'type': 'string',
            'module': 'test'
        })
        
        self.assertEqual(config.key, 'test.admin.config')
        
        # L'admin peut modifier
        config.sudo(self.admin_user).write({'value': 'modified_value'})
        self.assertEqual(config.value, 'modified_value')
        
        # L'admin peut supprimer
        config.sudo(self.admin_user).unlink()
    
    def test_config_access_greffier_chef(self):
        """Test d'accès à la configuration pour le greffier en chef"""
        # Le greffier en chef peut lire et modifier mais pas créer/supprimer
        config = self.Config.sudo(self.admin_user).create({
            'key': 'test.greffier_chef.config',
            'value': 'test_value',
            'type': 'string',
            'module': 'test'
        })
        
        # Peut lire
        config_read = self.Config.sudo(self.greffier_chef_user).browse(config.id)
        self.assertEqual(config_read.value, 'test_value')
        
        # Peut modifier
        config.sudo(self.greffier_chef_user).write({'value': 'modified_by_greffier_chef'})
        self.assertEqual(config.value, 'modified_by_greffier_chef')
    
    def test_config_access_magistrat_readonly(self):
        """Test d'accès en lecture seule à la configuration pour les magistrats"""
        config = self.Config.sudo(self.admin_user).create({
            'key': 'test.magistrat.config',
            'value': 'test_value',
            'type': 'string',
            'module': 'test'
        })
        
        # Peut lire
        config_read = self.Config.sudo(self.magistrat_user).browse(config.id)
        self.assertEqual(config_read.value, 'test_value')
        
        # Ne peut pas modifier
        with self.assertRaises(AccessError):
            config.sudo(self.magistrat_user).write({'value': 'should_fail'})
    
    def test_specialite_access_admin_greffier_chef(self):
        """Test d'accès aux spécialités pour admin et greffier en chef"""
        # Admin peut tout faire
        specialite = self.Specialite.sudo(self.admin_user).create({
            'name': 'Test Admin Spécialité',
            'code': 'TESTADM',
            'chambre': 'civile'
        })
        
        specialite.sudo(self.admin_user).write({'description': 'Modified by admin'})
        
        # Greffier en chef peut créer et modifier
        specialite2 = self.Specialite.sudo(self.greffier_chef_user).create({
            'name': 'Test Greffier Chef Spécialité',
            'code': 'TESTGRC',
            'chambre': 'penale'
        })
        
        specialite2.sudo(self.greffier_chef_user).write({'description': 'Modified by greffier chef'})
    
    def test_specialite_access_magistrat_readonly(self):
        """Test d'accès en lecture seule aux spécialités pour les magistrats"""
        specialite = self.Specialite.sudo(self.admin_user).create({
            'name': 'Test Magistrat Spécialité',
            'code': 'TESTMAG',
            'chambre': 'civile'
        })
        
        # Peut lire
        specialite_read = self.Specialite.sudo(self.magistrat_user).browse(specialite.id)
        self.assertEqual(specialite_read.name, 'Test Magistrat Spécialité')
        
        # Ne peut pas modifier
        with self.assertRaises(AccessError):
            specialite.sudo(self.magistrat_user).write({'description': 'should_fail'})
        
        # Ne peut pas créer
        with self.assertRaises(AccessError):
            self.Specialite.sudo(self.magistrat_user).create({
                'name': 'Should Fail',
                'code': 'FAIL',
                'chambre': 'civile'
            })
    
    def test_formation_access_premier_president(self):
        """Test d'accès aux formations pour le Premier Président"""
        formation = self.Formation.sudo(self.premier_president_user).create({
            'name': 'Test Premier Président Formation',
            'code': 'TESTPP',
            'chambre': 'civile',
            'nb_magistrats_requis': 5
        })
        
        formation.sudo(self.premier_president_user).write({'description': 'Modified by Premier Président'})
        
        # Le Premier Président peut tout faire sauf supprimer
        # (selon les règles de sécurité définies)
    
    def test_formation_access_magistrat_readonly(self):
        """Test d'accès en lecture seule aux formations pour les magistrats"""
        formation = self.Formation.sudo(self.admin_user).create({
            'name': 'Test Formation Readonly',
            'code': 'TESTRO',
            'chambre': 'civile',
            'nb_magistrats_requis': 5
        })
        
        # Peut lire
        formation_read = self.Formation.sudo(self.magistrat_user).browse(formation.id)
        self.assertEqual(formation_read.name, 'Test Formation Readonly')
        
        # Ne peut pas modifier
        with self.assertRaises(AccessError):
            formation.sudo(self.magistrat_user).write({'description': 'should_fail'})
    
    def test_audit_log_access_admin(self):
        """Test d'accès aux logs d'audit pour l'administrateur"""
        audit_log = self.AuditLog.with_context(audit_log_creation=True).create({
            'action': 'Test Admin Audit',
            'model': 'test.model',
            'operation_type': 'create',
            'user_id': self.admin_user.id
        })
        
        # L'admin peut lire
        audit_read = self.AuditLog.sudo(self.admin_user).browse(audit_log.id)
        self.assertEqual(audit_read.action, 'Test Admin Audit')
        
        # L'admin peut supprimer (pour maintenance)
        audit_log.sudo(self.admin_user).unlink()
    
    def test_audit_log_access_premier_president_limited(self):
        """Test d'accès limité aux logs d'audit pour le Premier Président"""
        # Créer des logs de différentes catégories
        audit_judicial = self.AuditLog.with_context(audit_log_creation=True).create({
            'action': 'Test Judicial Action',
            'model': 'test.model',
            'operation_type': 'create',
            'category': 'judicial',
            'user_id': self.admin_user.id
        })
        
        audit_data = self.AuditLog.with_context(audit_log_creation=True).create({
            'action': 'Test Data Action',
            'model': 'test.model',
            'operation_type': 'create',
            'category': 'data',
            'user_id': self.admin_user.id
        })
        
        # Le Premier Président peut voir les logs judiciaires et de sécurité
        # mais pas tous les logs de données (selon les règles définies)
        judicial_logs = self.AuditLog.sudo(self.premier_president_user).search([
            ('category', '=', 'judicial')
        ])
        self.assertIn(audit_judicial, judicial_logs)
    
    def test_audit_log_no_write_access(self):
        """Test que personne ne peut modifier les logs d'audit"""
        audit_log = self.AuditLog.with_context(audit_log_creation=True).create({
            'action': 'Test No Write',
            'model': 'test.model',
            'operation_type': 'create',
            'user_id': self.admin_user.id
        })
        
        # Même l'admin ne peut pas modifier
        with self.assertRaises(AccessError):
            audit_log.sudo(self.admin_user).write({'action': 'Modified'})
        
        # Le Premier Président non plus
        with self.assertRaises(AccessError):
            audit_log.sudo(self.premier_president_user).write({'action': 'Modified'})
    
    def test_user_own_data_access(self):
        """Test que les utilisateurs peuvent voir leurs propres données"""
        # Un magistrat peut voir ses propres informations
        user_data = self.User.sudo(self.magistrat_user).browse(self.magistrat_user.id)
        self.assertEqual(user_data.name, 'Magistrat Test')
        
        # Un magistrat peut modifier ses propres informations (limitées)
        self.magistrat_user.sudo(self.magistrat_user).write({
            'email': 'new_email@test.com'
        })
        self.assertEqual(self.magistrat_user.email, 'new_email@test.com')
    
    def test_user_cannot_access_others_data(self):
        """Test que les utilisateurs ne peuvent pas voir les données des autres"""
        # Un magistrat ne peut pas voir les données d'un autre utilisateur
        # (sauf si autorisé par les règles de sécurité)
        with self.assertRaises(AccessError):
            self.User.sudo(self.magistrat_user).browse(self.greffier_user.id).read(['email'])
    
    def test_matricule_generation_and_validation(self):
        """Test de génération et validation du matricule"""
        # Test de génération automatique
        new_user = self.User.create({
            'name': 'Test Matricule',
            'login': 'test_matricule',
            'email': 'matricule@test.com',
            'grade': 'conseiller'
        })
        
        self.assertTrue(new_user.matricule)
        self.assertTrue(new_user.matricule.startswith('MAG-'))
        
        # Test de validation du format
        with self.assertRaises(ValidationError):
            self.User.create({
                'name': 'Test Invalid Matricule',
                'login': 'test_invalid',
                'email': 'invalid@test.com',
                'grade': 'conseiller',
                'matricule': 'INVALID-FORMAT'
            })
    
    def test_user_grade_methods(self):
        """Test des méthodes de vérification de grade"""
        # Test is_magistrat
        self.assertTrue(self.magistrat_user.is_magistrat())
        self.assertTrue(self.premier_president_user.is_magistrat())
        self.assertFalse(self.greffier_user.is_magistrat())
        
        # Test is_greffier
        self.assertTrue(self.greffier_user.is_greffier())
        self.assertTrue(self.greffier_chef_user.is_greffier())
        self.assertFalse(self.magistrat_user.is_greffier())
    
    def test_compte_verrouillage(self):
        """Test du système de verrouillage de compte"""
        # Test de basculement du verrouillage
        self.assertFalse(self.magistrat_user.compte_verrouille)
        
        self.magistrat_user.toggle_compte_verrouille()
        self.assertTrue(self.magistrat_user.compte_verrouille)
        
        self.magistrat_user.toggle_compte_verrouille()
        self.assertFalse(self.magistrat_user.compte_verrouille)
        self.assertEqual(self.magistrat_user.nb_tentatives_connexion, 0)
    
    def test_security_groups_hierarchy(self):
        """Test de la hiérarchie des groupes de sécurité"""
        # Vérifier que les groupes existent
        self.assertTrue(self.group_admin)
        self.assertTrue(self.group_premier_president)
        self.assertTrue(self.group_magistrat)
        self.assertTrue(self.group_greffier)
        self.assertTrue(self.group_greffier_chef)
        
        # Vérifier les catégories
        category = self.env.ref('cour_supreme_base.module_category_cour_supreme')
        self.assertTrue(category)
        self.assertEqual(category.name, 'Cour Suprême')