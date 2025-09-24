# -*- coding: utf-8 -*-

from odoo.tests.common import TransactionCase
from odoo.exceptions import AccessError
import json


class TestAuditLog(TransactionCase):
    
    def setUp(self):
        super().setUp()
        self.AuditLog = self.env['cour.supreme.audit.log']
        self.User = self.env['res.users']
        
        # Créer un utilisateur de test
        self.test_user = self.User.create({
            'name': 'Test User',
            'login': 'testuser',
            'email': 'test@example.com'
        })
    
    def test_create_audit_log_direct_forbidden(self):
        """Test que la création directe d'audit log est interdite"""
        with self.assertRaises(AccessError):
            self.AuditLog.create({
                'action': 'Test Action',
                'model': 'test.model',
                'operation_type': 'create',
                'user_id': self.test_user.id
            })
    
    def test_create_audit_log_with_context(self):
        """Test de création d'audit log avec contexte spécial"""
        audit_log = self.AuditLog.with_context(audit_log_creation=True).create({
            'action': 'Test Action',
            'model': 'test.model',
            'operation_type': 'create',
            'user_id': self.test_user.id,
            'category': 'data',
            'severity': 'low'
        })
        
        self.assertEqual(audit_log.action, 'Test Action')
        self.assertEqual(audit_log.model, 'test.model')
        self.assertEqual(audit_log.operation_type, 'create')
        self.assertEqual(audit_log.user_id, self.test_user)
    
    def test_write_audit_log_forbidden(self):
        """Test que la modification d'audit log est interdite"""
        audit_log = self.AuditLog.with_context(audit_log_creation=True).create({
            'action': 'Test Action',
            'model': 'test.model',
            'operation_type': 'create',
            'user_id': self.test_user.id
        })
        
        with self.assertRaises(AccessError):
            audit_log.write({'action': 'Modified Action'})
    
    def test_unlink_audit_log_forbidden_normal_user(self):
        """Test que la suppression d'audit log est interdite pour utilisateur normal"""
        audit_log = self.AuditLog.with_context(audit_log_creation=True).create({
            'action': 'Test Action',
            'model': 'test.model',
            'operation_type': 'create',
            'user_id': self.test_user.id
        })
        
        with self.assertRaises(AccessError):
            audit_log.unlink()
    
    def test_log_action_utility_method(self):
        """Test de la méthode utilitaire log_action"""
        old_values = {'field1': 'old_value1', 'field2': 'old_value2'}
        new_values = {'field1': 'new_value1', 'field2': 'new_value2'}
        
        audit_log = self.AuditLog.log_action(
            action='Test Log Action',
            model='test.model',
            res_id=123,
            res_name='Test Record',
            operation_type='write',
            old_values=old_values,
            new_values=new_values,
            category='data',
            severity='medium'
        )
        
        self.assertTrue(audit_log)
        self.assertEqual(audit_log.action, 'Test Log Action')
        self.assertEqual(audit_log.model, 'test.model')
        self.assertEqual(audit_log.res_id, 123)
        self.assertEqual(audit_log.res_name, 'Test Record')
        self.assertEqual(audit_log.operation_type, 'write')
        self.assertEqual(audit_log.category, 'data')
        self.assertEqual(audit_log.severity, 'medium')
        
        # Vérifier les valeurs JSON
        self.assertEqual(json.loads(audit_log.old_values), old_values)
        self.assertEqual(json.loads(audit_log.new_values), new_values)
        
        # Vérifier les champs modifiés
        self.assertIn('field1', audit_log.changed_fields)
        self.assertIn('field2', audit_log.changed_fields)
    
    def test_log_security_event(self):
        """Test de la méthode log_security_event"""
        audit_log = self.AuditLog.log_security_event(
            event='Login Failed',
            details='Invalid password',
            severity='high'
        )
        
        self.assertTrue(audit_log)
        self.assertIn('Événement de sécurité', audit_log.action)
        self.assertIn('Login Failed', audit_log.action)
        self.assertEqual(audit_log.category, 'security')
        self.assertEqual(audit_log.severity, 'high')
        self.assertEqual(audit_log.model, 'res.users')
    
    def test_log_judicial_action(self):
        """Test de la méthode log_judicial_action"""
        audit_log = self.AuditLog.log_judicial_action(
            action='Création arrêt',
            model='cour.supreme.arret',
            res_id=456,
            res_name='Arrêt n°123/2024',
            details='Arrêt créé par le magistrat'
        )
        
        self.assertTrue(audit_log)
        self.assertIn('Action judiciaire', audit_log.action)
        self.assertIn('Création arrêt', audit_log.action)
        self.assertEqual(audit_log.category, 'judicial')
        self.assertEqual(audit_log.severity, 'high')
        self.assertEqual(audit_log.model, 'cour.supreme.arret')
        self.assertEqual(audit_log.res_id, 456)
    
    def test_compute_display_name(self):
        """Test du calcul du nom d'affichage"""
        audit_log = self.AuditLog.with_context(audit_log_creation=True).create({
            'action': 'Test Display Name',
            'model': 'test.model',
            'operation_type': 'create',
            'user_id': self.test_user.id
        })
        
        display_name = audit_log.display_name_computed
        self.assertIn('Test Display Name', display_name)
        self.assertIn(self.test_user.name, display_name)
    
    def test_get_user_activity_stats(self):
        """Test des statistiques d'activité utilisateur"""
        # Créer quelques logs d'audit pour l'utilisateur
        for i in range(3):
            self.AuditLog.log_action(
                action=f'Action {i}',
                model='test.model',
                operation_type='create',
                category='data'
            )
        
        # Créer un log de sécurité
        self.AuditLog.log_security_event('Test Security Event')
        
        stats = self.AuditLog.get_user_activity_stats(self.env.user.id, days=30)
        
        self.assertIsInstance(stats, dict)
        self.assertIn('total_actions', stats)
        self.assertIn('by_operation', stats)
        self.assertIn('by_category', stats)
        self.assertIn('by_day', stats)
        self.assertIn('last_activity', stats)
        
        # Vérifier qu'on a au moins les actions créées
        self.assertGreaterEqual(stats['total_actions'], 4)
    
    def test_action_view_related_record(self):
        """Test de l'action pour voir l'enregistrement lié"""
        audit_log = self.AuditLog.with_context(audit_log_creation=True).create({
            'action': 'Test Related Record',
            'model': 'res.users',
            'res_id': self.test_user.id,
            'operation_type': 'create',
            'user_id': self.test_user.id
        })
        
        action = audit_log.action_view_related_record()
        
        self.assertIsInstance(action, dict)
        self.assertEqual(action['res_model'], 'res.users')
        self.assertEqual(action['res_id'], self.test_user.id)
        self.assertEqual(action['view_mode'], 'form')
    
    def test_action_view_related_record_no_data(self):
        """Test de l'action sans données liées"""
        audit_log = self.AuditLog.with_context(audit_log_creation=True).create({
            'action': 'Test No Related',
            'model': '',
            'operation_type': 'create',
            'user_id': self.test_user.id
        })
        
        action = audit_log.action_view_related_record()
        self.assertFalse(action)
    
    def test_changed_fields_calculation(self):
        """Test du calcul des champs modifiés"""
        old_values = {
            'field1': 'old1',
            'field2': 'old2',
            'field3': 'same'
        }
        new_values = {
            'field1': 'new1',
            'field2': 'old2',  # Pas de changement
            'field3': 'same',  # Pas de changement
            'field4': 'new4'   # Nouveau champ
        }
        
        audit_log = self.AuditLog.log_action(
            action='Test Changed Fields',
            model='test.model',
            operation_type='write',
            old_values=old_values,
            new_values=new_values
        )
        
        changed_fields = audit_log.changed_fields.split(', ')
        self.assertIn('field1', changed_fields)
        self.assertNotIn('field2', changed_fields)
        self.assertNotIn('field3', changed_fields)
        # field4 est nouveau, donc considéré comme changé
        self.assertIn('field4', changed_fields)