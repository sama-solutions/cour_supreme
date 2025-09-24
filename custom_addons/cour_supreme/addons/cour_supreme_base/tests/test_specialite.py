# -*- coding: utf-8 -*-

from odoo.tests.common import TransactionCase
from odoo.exceptions import ValidationError


class TestSpecialite(TransactionCase):
    
    def setUp(self):
        super().setUp()
        self.Specialite = self.env['cour.supreme.specialite']
    
    def test_create_specialite(self):
        """Test de création d'une spécialité"""
        specialite = self.Specialite.create({
            'name': 'Test Spécialité',
            'code': 'TEST',
            'chambre': 'civile',
            'description': 'Description de test'
        })
        self.assertEqual(specialite.name, 'Test Spécialité')
        self.assertEqual(specialite.code, 'TEST')
        self.assertEqual(specialite.chambre, 'civile')
        self.assertTrue(specialite.active)
    
    def test_code_format_validation(self):
        """Test de validation du format du code"""
        # Code valide
        specialite = self.Specialite.create({
            'name': 'Test Valid Code',
            'code': 'VALID',
            'chambre': 'civile'
        })
        self.assertEqual(specialite.code, 'VALID')
        
        # Code invalide (minuscules)
        with self.assertRaises(ValidationError):
            self.Specialite.create({
                'name': 'Test Invalid Code',
                'code': 'invalid',
                'chambre': 'civile'
            })
        
        # Code invalide (avec chiffres)
        with self.assertRaises(ValidationError):
            self.Specialite.create({
                'name': 'Test Invalid Code',
                'code': 'TEST123',
                'chambre': 'civile'
            })
    
    def test_code_auto_format(self):
        """Test du formatage automatique du code"""
        specialite = self.Specialite.create({
            'name': 'Test Auto Format',
            'code': 'test',  # Minuscules
            'chambre': 'civile'
        })
        # Le code devrait être automatiquement converti en majuscules
        # mais échouera à la validation car il contient des minuscules
        with self.assertRaises(ValidationError):
            pass
    
    def test_unique_code_constraint(self):
        """Test de la contrainte d'unicité du code"""
        self.Specialite.create({
            'name': 'Première spécialité',
            'code': 'UNIQUE',
            'chambre': 'civile'
        })
        
        with self.assertRaises(Exception):
            self.Specialite.create({
                'name': 'Deuxième spécialité',
                'code': 'UNIQUE',
                'chambre': 'penale'
            })
    
    def test_unique_name_chambre_constraint(self):
        """Test de la contrainte d'unicité nom/chambre"""
        self.Specialite.create({
            'name': 'Droit Civil',
            'code': 'CIV1',
            'chambre': 'civile'
        })
        
        # Même nom dans la même chambre -> erreur
        with self.assertRaises(Exception):
            self.Specialite.create({
                'name': 'Droit Civil',
                'code': 'CIV2',
                'chambre': 'civile'
            })
        
        # Même nom dans une chambre différente -> OK
        specialite2 = self.Specialite.create({
            'name': 'Droit Civil',
            'code': 'PENCIV',
            'chambre': 'penale'
        })
        self.assertEqual(specialite2.name, 'Droit Civil')
        self.assertEqual(specialite2.chambre, 'penale')
    
    def test_name_get(self):
        """Test de l'affichage personnalisé du nom"""
        specialite = self.Specialite.create({
            'name': 'Droit Civil',
            'code': 'CIV',
            'chambre': 'civile'
        })
        
        name_get_result = specialite.name_get()
        self.assertEqual(len(name_get_result), 1)
        self.assertIn('[CIV]', name_get_result[0][1])
        self.assertIn('Droit Civil', name_get_result[0][1])
        self.assertIn('Civile', name_get_result[0][1])
    
    def test_name_search(self):
        """Test de la recherche par nom et code"""
        specialite = self.Specialite.create({
            'name': 'Droit Commercial',
            'code': 'COM',
            'chambre': 'civile'
        })
        
        # Recherche par nom
        results = self.Specialite._name_search('Commercial')
        self.assertIn(specialite.id, results)
        
        # Recherche par code
        results = self.Specialite._name_search('COM')
        self.assertIn(specialite.id, results)
    
    def test_toggle_active(self):
        """Test de basculement de l'état actif"""
        specialite = self.Specialite.create({
            'name': 'Test Toggle',
            'code': 'TOGGLE',
            'chambre': 'civile'
        })
        
        self.assertTrue(specialite.active)
        
        specialite.toggle_active()
        self.assertFalse(specialite.active)
        
        specialite.toggle_active()
        self.assertTrue(specialite.active)
    
    def test_get_specialites_by_chambre(self):
        """Test de récupération des spécialités par chambre"""
        # Créer des spécialités dans différentes chambres
        self.Specialite.create({
            'name': 'Spé Civile 1',
            'code': 'CIV1',
            'chambre': 'civile'
        })
        self.Specialite.create({
            'name': 'Spé Civile 2',
            'code': 'CIV2',
            'chambre': 'civile'
        })
        self.Specialite.create({
            'name': 'Spé Pénale',
            'code': 'PEN1',
            'chambre': 'penale'
        })
        
        # Test récupération chambre civile
        civiles = self.Specialite.get_specialites_by_chambre('civile')
        self.assertEqual(len(civiles), 2)
        
        # Test récupération chambre pénale
        penales = self.Specialite.get_specialites_by_chambre('penale')
        self.assertEqual(len(penales), 1)
        
        # Test chambre inexistante
        inexistantes = self.Specialite.get_specialites_by_chambre('inexistante')
        self.assertEqual(len(inexistantes), 0)
    
    def test_compute_stats(self):
        """Test du calcul des statistiques"""
        specialite = self.Specialite.create({
            'name': 'Test Stats',
            'code': 'STATS',
            'chambre': 'civile'
        })
        
        # Au début, pas de formations ni magistrats
        self.assertEqual(specialite.nb_formations, 0)
        self.assertEqual(specialite.nb_magistrats, 0)
        
        # Les statistiques seront mises à jour quand on ajoutera
        # des formations et magistrats (dans les autres modules)