# -*- coding: utf-8 -*-

from odoo.tests.common import TransactionCase
from odoo.exceptions import ValidationError


class TestFormation(TransactionCase):
    
    def setUp(self):
        super().setUp()
        self.Formation = self.env['cour.supreme.formation']
        self.User = self.env['res.users']
        self.Specialite = self.env['cour.supreme.specialite']
        
        # Créer une spécialité de test
        self.specialite_test = self.Specialite.create({
            'name': 'Test Spécialité',
            'code': 'TEST',
            'chambre': 'civile'
        })
        
        # Créer des utilisateurs de test
        self.magistrat1 = self.User.create({
            'name': 'Magistrat Test 1',
            'login': 'magistrat1',
            'email': 'magistrat1@test.com',
            'grade': 'conseiller'
        })
        
        self.magistrat2 = self.User.create({
            'name': 'Magistrat Test 2',
            'login': 'magistrat2',
            'email': 'magistrat2@test.com',
            'grade': 'president_chambre'
        })
    
    def test_create_formation(self):
        """Test de création d'une formation"""
        formation = self.Formation.create({
            'name': 'Formation Test',
            'code': 'TEST1',
            'chambre': 'civile',
            'nb_magistrats_requis': 5
        })
        
        self.assertEqual(formation.name, 'Formation Test')
        self.assertEqual(formation.code, 'TEST1')
        self.assertEqual(formation.chambre, 'civile')
        self.assertEqual(formation.nb_magistrats_requis, 5)
        self.assertTrue(formation.active)
    
    def test_quorum_computation(self):
        """Test du calcul du quorum"""
        formation = self.Formation.create({
            'name': 'Formation Quorum',
            'code': 'QUORUM',
            'chambre': 'civile',
            'nb_magistrats_requis': 5
        })
        
        # Quorum = (5 // 2) + 1 = 3
        self.assertEqual(formation.nb_magistrats_quorum, 3)
        
        formation.nb_magistrats_requis = 7
        # Quorum = (7 // 2) + 1 = 4
        self.assertEqual(formation.nb_magistrats_quorum, 4)
    
    def test_unique_code_constraint(self):
        """Test de la contrainte d'unicité du code"""
        self.Formation.create({
            'name': 'Formation 1',
            'code': 'UNIQUE',
            'chambre': 'civile',
            'nb_magistrats_requis': 5
        })
        
        with self.assertRaises(Exception):
            self.Formation.create({
                'name': 'Formation 2',
                'code': 'UNIQUE',
                'chambre': 'penale',
                'nb_magistrats_requis': 5
            })
    
    def test_unique_name_chambre_constraint(self):
        """Test de la contrainte d'unicité nom/chambre"""
        self.Formation.create({
            'name': 'Formation Civile',
            'code': 'CIV1',
            'chambre': 'civile',
            'nb_magistrats_requis': 5
        })
        
        # Même nom dans la même chambre -> erreur
        with self.assertRaises(Exception):
            self.Formation.create({
                'name': 'Formation Civile',
                'code': 'CIV2',
                'chambre': 'civile',
                'nb_magistrats_requis': 5
            })
        
        # Même nom dans une chambre différente -> OK
        formation2 = self.Formation.create({
            'name': 'Formation Civile',
            'code': 'PENCIV',
            'chambre': 'penale',
            'nb_magistrats_requis': 5
        })
        self.assertEqual(formation2.name, 'Formation Civile')
        self.assertEqual(formation2.chambre, 'penale')
    
    def test_nb_magistrats_requis_constraint(self):
        """Test de la contrainte sur le nombre de magistrats requis"""
        with self.assertRaises(Exception):
            self.Formation.create({
                'name': 'Formation Invalid',
                'code': 'INVALID',
                'chambre': 'civile',
                'nb_magistrats_requis': 0  # Doit être > 0
            })
    
    def test_president_in_magistrats_constraint(self):
        """Test que le président doit faire partie des magistrats"""
        formation = self.Formation.create({
            'name': 'Formation President Test',
            'code': 'PRESTEST',
            'chambre': 'civile',
            'nb_magistrats_requis': 2,
            'magistrat_ids': [(6, 0, [self.magistrat1.id, self.magistrat2.id])]
        })
        
        # Assigner un président qui fait partie des magistrats -> OK
        formation.president_id = self.magistrat2.id
        
        # Créer un autre magistrat non dans la formation
        magistrat3 = self.User.create({
            'name': 'Magistrat Test 3',
            'login': 'magistrat3',
            'email': 'magistrat3@test.com',
            'grade': 'conseiller'
        })
        
        # Assigner un président qui ne fait pas partie des magistrats -> Erreur
        with self.assertRaises(ValidationError):
            formation.president_id = magistrat3.id
    
    def test_nb_magistrats_suffisant_constraint(self):
        """Test qu'il y a assez de magistrats dans la formation"""
        formation = self.Formation.create({
            'name': 'Formation Magistrats Test',
            'code': 'MAGTEST',
            'chambre': 'civile',
            'nb_magistrats_requis': 5
        })
        
        # Ajouter moins de magistrats que requis -> Erreur
        with self.assertRaises(ValidationError):
            formation.magistrat_ids = [(6, 0, [self.magistrat1.id])]  # 1 < 5
    
    def test_specialites_chambre_constraint(self):
        """Test que les spécialités correspondent à la chambre"""
        # Créer une spécialité d'une autre chambre
        specialite_penale = self.Specialite.create({
            'name': 'Spécialité Pénale',
            'code': 'PENAL',
            'chambre': 'penale'
        })
        
        formation = self.Formation.create({
            'name': 'Formation Chambre Test',
            'code': 'CHAMTEST',
            'chambre': 'civile',
            'nb_magistrats_requis': 2
        })
        
        # Ajouter une spécialité de la même chambre -> OK
        formation.specialite_ids = [(6, 0, [self.specialite_test.id])]
        
        # Ajouter une spécialité d'une autre chambre -> Erreur
        with self.assertRaises(ValidationError):
            formation.specialite_ids = [(6, 0, [specialite_penale.id])]
        
        # Exception pour l'assemblée plénière
        formation_pleniere = self.Formation.create({
            'name': 'Assemblée Plénière',
            'code': 'PLEN',
            'chambre': 'pleniere',
            'nb_magistrats_requis': 10
        })
        
        # L'assemblée plénière peut avoir des spécialités de toutes chambres
        formation_pleniere.specialite_ids = [(6, 0, [self.specialite_test.id, specialite_penale.id])]
    
    def test_name_get(self):
        """Test de l'affichage personnalisé du nom"""
        formation = self.Formation.create({
            'name': 'Formation Test',
            'code': 'TEST',
            'chambre': 'civile',
            'nb_magistrats_requis': 5
        })
        
        name_get_result = formation.name_get()
        self.assertEqual(len(name_get_result), 1)
        self.assertIn('[TEST]', name_get_result[0][1])
        self.assertIn('Formation Test', name_get_result[0][1])
        self.assertIn('Civile', name_get_result[0][1])
    
    def test_name_search(self):
        """Test de la recherche par nom et code"""
        formation = self.Formation.create({
            'name': 'Formation Recherche',
            'code': 'SEARCH',
            'chambre': 'civile',
            'nb_magistrats_requis': 5
        })
        
        # Recherche par nom
        results = self.Formation._name_search('Recherche')
        self.assertIn(formation.id, results)
        
        # Recherche par code
        results = self.Formation._name_search('SEARCH')
        self.assertIn(formation.id, results)
    
    def test_get_formations_disponibles(self):
        """Test de récupération des formations disponibles"""
        formation1 = self.Formation.create({
            'name': 'Formation Civile',
            'code': 'CIV1',
            'chambre': 'civile',
            'nb_magistrats_requis': 5,
            'specialite_ids': [(6, 0, [self.specialite_test.id])]
        })
        
        formation2 = self.Formation.create({
            'name': 'Formation Pénale',
            'code': 'PEN1',
            'chambre': 'penale',
            'nb_magistrats_requis': 5
        })
        
        # Test par chambre
        formations_civiles = self.Formation.get_formations_disponibles(chambre='civile')
        self.assertIn(formation1, formations_civiles)
        self.assertNotIn(formation2, formations_civiles)
        
        # Test par spécialité
        formations_specialite = self.Formation.get_formations_disponibles(
            specialite_id=self.specialite_test.id
        )
        self.assertIn(formation1, formations_specialite)
        self.assertNotIn(formation2, formations_specialite)
    
    def test_compute_stats(self):
        """Test du calcul des statistiques"""
        formation = self.Formation.create({
            'name': 'Formation Stats',
            'code': 'STATS',
            'chambre': 'civile',
            'nb_magistrats_requis': 2,
            'magistrat_ids': [(6, 0, [self.magistrat1.id, self.magistrat2.id])]
        })
        
        # Vérifier le nombre de magistrats
        self.assertEqual(formation.nb_magistrats_total, 2)
        
        # Les autres statistiques seront calculées avec les autres modules
        self.assertEqual(formation.nb_dossiers_en_cours, 0)
        self.assertEqual(formation.nb_dossiers_total, 0)
    
    def test_charge_travail_computation(self):
        """Test du calcul de la charge de travail"""
        formation = self.Formation.create({
            'name': 'Formation Charge',
            'code': 'CHARGE',
            'chambre': 'civile',
            'nb_magistrats_requis': 5
        })
        
        # Sans dossiers, charge = 0
        self.assertEqual(formation.charge_travail, 0.0)
        
        # La charge sera calculée quand on aura des dossiers
        # (implémenté dans les modules suivants)
    
    def test_get_charge_travail_color(self):
        """Test de la couleur selon la charge de travail"""
        formation = self.Formation.create({
            'name': 'Formation Color',
            'code': 'COLOR',
            'chambre': 'civile',
            'nb_magistrats_requis': 5
        })
        
        # Charge faible -> success
        self.assertEqual(formation.get_charge_travail_color(), 'success')