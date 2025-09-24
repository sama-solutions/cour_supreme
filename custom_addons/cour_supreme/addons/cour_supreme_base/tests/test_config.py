# -*- coding: utf-8 -*-

from odoo.tests.common import TransactionCase
from odoo.exceptions import ValidationError
import json


class TestCourSupremeConfig(TransactionCase):
    
    def setUp(self):
        super().setUp()
        self.Config = self.env['cour.supreme.config']
    
    def test_create_config_string(self):
        """Test de création d'une configuration de type string"""
        config = self.Config.create({
            'key': 'test.string',
            'value': 'test_value',
            'type': 'string',
            'description': 'Test configuration',
            'module': 'test_module'
        })
        self.assertEqual(config.key, 'test.string')
        self.assertEqual(config.value, 'test_value')
        self.assertEqual(config.type, 'string')
    
    def test_create_config_boolean(self):
        """Test de création d'une configuration de type boolean"""
        config = self.Config.create({
            'key': 'test.boolean',
            'value': 'true',
            'type': 'boolean',
            'description': 'Test boolean configuration',
            'module': 'test_module'
        })
        self.assertEqual(config.get_param('test.boolean'), True)
        
        config.value = 'false'
        self.assertEqual(config.get_param('test.boolean'), False)
    
    def test_create_config_integer(self):
        """Test de création d'une configuration de type integer"""
        config = self.Config.create({
            'key': 'test.integer',
            'value': '42',
            'type': 'integer',
            'description': 'Test integer configuration',
            'module': 'test_module'
        })
        self.assertEqual(config.get_param('test.integer'), 42)
    
    def test_create_config_json(self):
        """Test de création d'une configuration de type JSON"""
        test_data = {'key1': 'value1', 'key2': 42}
        config = self.Config.create({
            'key': 'test.json',
            'value': json.dumps(test_data),
            'type': 'json',
            'description': 'Test JSON configuration',
            'module': 'test_module'
        })
        self.assertEqual(config.get_param('test.json'), test_data)
    
    def test_unique_key_constraint(self):
        """Test de la contrainte d'unicité de la clé"""
        self.Config.create({
            'key': 'test.unique',
            'value': 'value1',
            'type': 'string',
            'module': 'test_module'
        })
        
        with self.assertRaises(Exception):
            self.Config.create({
                'key': 'test.unique',
                'value': 'value2',
                'type': 'string',
                'module': 'test_module'
            })
    
    def test_invalid_boolean_value(self):
        """Test de validation d'une valeur booléenne invalide"""
        with self.assertRaises(ValidationError):
            self.Config.create({
                'key': 'test.invalid_boolean',
                'value': 'invalid',
                'type': 'boolean',
                'module': 'test_module'
            })
    
    def test_invalid_integer_value(self):
        """Test de validation d'une valeur entière invalide"""
        with self.assertRaises(ValidationError):
            self.Config.create({
                'key': 'test.invalid_integer',
                'value': 'not_a_number',
                'type': 'integer',
                'module': 'test_module'
            })
    
    def test_invalid_json_value(self):
        """Test de validation d'une valeur JSON invalide"""
        with self.assertRaises(ValidationError):
            self.Config.create({
                'key': 'test.invalid_json',
                'value': '{invalid json}',
                'type': 'json',
                'module': 'test_module'
            })
    
    def test_get_param_default(self):
        """Test de récupération d'un paramètre avec valeur par défaut"""
        result = self.Config.get_param('non.existent.key', 'default_value')
        self.assertEqual(result, 'default_value')
    
    def test_set_param(self):
        """Test de définition d'un paramètre"""
        self.Config.set_param('test.set_param', 'test_value', 'string', 'Test description')
        
        config = self.Config.search([('key', '=', 'test.set_param')])
        self.assertEqual(len(config), 1)
        self.assertEqual(config.value, 'test_value')
        self.assertEqual(config.type, 'string')
        self.assertEqual(config.description, 'Test description')
    
    def test_set_param_update(self):
        """Test de mise à jour d'un paramètre existant"""
        # Créer le paramètre
        self.Config.set_param('test.update', 'initial_value', 'string')
        
        # Le mettre à jour
        self.Config.set_param('test.update', 'updated_value', 'string')
        
        # Vérifier qu'il n'y a qu'un seul enregistrement
        configs = self.Config.search([('key', '=', 'test.update')])
        self.assertEqual(len(configs), 1)
        self.assertEqual(configs.value, 'updated_value')
    
    def test_display_value_computation(self):
        """Test du calcul de la valeur d'affichage"""
        # Test boolean
        config_bool = self.Config.create({
            'key': 'test.display_bool',
            'value': 'true',
            'type': 'boolean',
            'module': 'test_module'
        })
        self.assertEqual(config_bool.display_value, 'Oui')
        
        # Test JSON
        test_data = {'test': 'value'}
        config_json = self.Config.create({
            'key': 'test.display_json',
            'value': json.dumps(test_data),
            'type': 'json',
            'module': 'test_module'
        })
        self.assertIn('test', config_json.display_value)
        self.assertIn('value', config_json.display_value)