# -*- coding: utf-8 -*-

from odoo.tests.common import TransactionCase
from odoo.exceptions import ValidationError
from datetime import datetime, timedelta


class TestFiscaliteModels(TransactionCase):
    """Tests des modèles du module fiscalité"""
    
    def setUp(self):
        super().setUp()
        
        # Créer un partner de test
        self.partner_test = self.env['res.partner'].create({
            'name': 'Contribuable Test',
            'email': 'test@fiscalite.sn',
            'phone': '+221 77 123 45 67',
            'street': 'Avenue Test',
            'city': 'Dakar',
            'country_id': self.env.ref('base.sn').id,
        })
        
        # Créer une zone de test
        self.zone_test = self.env['fiscalite.zone'].create({
            'name': 'Zone Test',
            'code': 'ZT',
            'type_zone': 'centre',
            'niveau_developpement': 'eleve',
            'coefficient_foncier': 1.2,
            'coefficient_commercial': 1.5,
        })
        
        # Créer un type de taxe de test
        self.type_taxe_test = self.env['fiscalite.type.taxe'].create({
            'name': 'Taxe Test',
            'code': 'TT',
            'categorie': 'fonciere',
            'mode_calcul': 'fixe',
            'periodicite': 'annuelle',
            'jour_echeance': 30,
        })
        
        # Créer un barème de test
        self.bareme_test = self.env['fiscalite.bareme'].create({
            'type_taxe_id': self.type_taxe_test.id,
            'name': 'Barème Test 2024',
            'date_debut': datetime.now().strftime('%Y-01-01'),
            'montant_fixe': 50000,
            'state': 'valide',
        })
    
    def test_01_contribuable_creation(self):
        """Test de création d'un contribuable"""
        contribuable = self.env['fiscalite.contribuable'].create({
            'partner_id': self.partner_test.id,
            'categorie_contribuable': 'particulier',
            'statut_fiscal': 'actif',
        })
        
        self.assertTrue(contribuable.numero_fiscal)
        self.assertEqual(contribuable.name, self.partner_test.name)
        self.assertEqual(contribuable.email, self.partner_test.email)
        self.assertTrue(contribuable.display_name)
    
    def test_02_propriete_creation(self):
        """Test de création d'une propriété"""
        contribuable = self.env['fiscalite.contribuable'].create({
            'partner_id': self.partner_test.id,
            'categorie_contribuable': 'particulier',
        })
        
        propriete = self.env['fiscalite.propriete'].create({
            'name': 'Propriété Test',
            'contribuable_id': contribuable.id,
            'zone_id': self.zone_test.id,
            'type_propriete': 'maison_individuelle',
            'usage_principal': 'habitation',
            'surface_totale': 500,
            'surface_batie': 200,
            'valeur_locative': 1000000,
        })
        
        self.assertTrue(propriete.numero_propriete)
        self.assertEqual(propriete.surface_non_batie, 300)
        self.assertEqual(propriete.coefficient_zone, 1.2)
    
    def test_03_avis_imposition_creation(self):
        """Test de création d'un avis d'imposition"""
        contribuable = self.env['fiscalite.contribuable'].create({
            'partner_id': self.partner_test.id,
            'categorie_contribuable': 'particulier',
        })
        
        avis = self.env['fiscalite.avis.imposition'].create({
            'contribuable_id': contribuable.id,
            'type_taxe_id': self.type_taxe_test.id,
            'montant_principal': 100000,
        })
        
        self.assertTrue(avis.name)
        self.assertEqual(avis.state, 'brouillon')
        self.assertTrue(avis.date_echeance)
        self.assertEqual(avis.montant_total, 100000)
    
    def test_04_paiement_creation(self):
        """Test de création d'un paiement"""
        contribuable = self.env['fiscalite.contribuable'].create({
            'partner_id': self.partner_test.id,
            'categorie_contribuable': 'particulier',
        })
        
        avis = self.env['fiscalite.avis.imposition'].create({
            'contribuable_id': contribuable.id,
            'type_taxe_id': self.type_taxe_test.id,
            'montant_principal': 100000,
        })
        
        paiement = self.env['fiscalite.paiement'].create({
            'contribuable_id': contribuable.id,
            'avis_imposition_id': avis.id,
            'montant': 50000,
            'mode_paiement': 'especes',
        })
        
        self.assertTrue(paiement.name)
        self.assertEqual(paiement.state, 'brouillon')
        self.assertEqual(paiement.solde_avant_paiement, 100000)
        self.assertEqual(paiement.solde_apres_paiement, 100000)  # Pas encore validé
    
    def test_05_exoneration_creation(self):
        """Test de création d'une exonération"""
        contribuable = self.env['fiscalite.contribuable'].create({
            'partner_id': self.partner_test.id,
            'categorie_contribuable': 'particulier',
        })
        
        exoneration = self.env['fiscalite.exoneration'].create({
            'name': 'Exonération Test',
            'contribuable_id': contribuable.id,
            'type_exoneration': 'partielle',
            'motif_exoneration': 'handicap',
            'pourcentage_exoneration': 50.0,
            'date_debut': datetime.now().strftime('%Y-%m-%d'),
            'toutes_taxes': True,
        })
        
        self.assertTrue(exoneration.numero_exoneration)
        self.assertEqual(exoneration.state, 'brouillon')
        self.assertTrue(exoneration.display_name)
    
    def test_06_calcul_majorations(self):
        """Test du calcul des majorations"""
        # Créer un avis avec une date d'échéance passée
        contribuable = self.env['fiscalite.contribuable'].create({
            'partner_id': self.partner_test.id,
            'categorie_contribuable': 'particulier',
        })
        
        date_passee = datetime.now() - timedelta(days=45)
        avis = self.env['fiscalite.avis.imposition'].create({
            'contribuable_id': contribuable.id,
            'type_taxe_id': self.type_taxe_test.id,
            'montant_principal': 100000,
            'date_emission': date_passee.strftime('%Y-%m-%d'),
            'date_echeance': (date_passee + timedelta(days=30)).strftime('%Y-%m-%d'),
            'state': 'emis',
        })
        
        # Forcer le recalcul
        avis._compute_retard()
        avis._compute_majorations()
        
        self.assertTrue(avis.jours_retard > 0)
        self.assertTrue(avis.est_en_retard)
        # Les majorations dépendent de la configuration du type de taxe
    
    def test_07_contraintes_validation(self):
        """Test des contraintes de validation"""
        contribuable = self.env['fiscalite.contribuable'].create({
            'partner_id': self.partner_test.id,
            'categorie_contribuable': 'particulier',
        })
        
        # Test contrainte montant négatif
        with self.assertRaises(ValidationError):
            self.env['fiscalite.avis.imposition'].create({
                'contribuable_id': contribuable.id,
                'type_taxe_id': self.type_taxe_test.id,
                'montant_principal': -1000,
            })
        
        # Test contrainte pourcentage exonération
        with self.assertRaises(ValidationError):
            self.env['fiscalite.exoneration'].create({
                'name': 'Exonération Invalide',
                'contribuable_id': contribuable.id,
                'type_exoneration': 'partielle',
                'motif_exoneration': 'handicap',
                'pourcentage_exoneration': 150.0,  # > 100%
                'date_debut': datetime.now().strftime('%Y-%m-%d'),
                'toutes_taxes': True,
            })
    
    def test_08_sequences_automatiques(self):
        """Test des séquences automatiques"""
        contribuable1 = self.env['fiscalite.contribuable'].create({
            'partner_id': self.partner_test.id,
            'categorie_contribuable': 'particulier',
        })
        
        partner2 = self.env['res.partner'].create({
            'name': 'Contribuable Test 2',
            'email': 'test2@fiscalite.sn',
        })
        
        contribuable2 = self.env['fiscalite.contribuable'].create({
            'partner_id': partner2.id,
            'categorie_contribuable': 'professionnel',
        })
        
        # Vérifier que les numéros sont différents
        self.assertNotEqual(contribuable1.numero_fiscal, contribuable2.numero_fiscal)
        self.assertTrue(contribuable1.numero_fiscal.startswith('FC'))
        self.assertTrue(contribuable2.numero_fiscal.startswith('FC'))
    
    def test_09_calculs_totaux_contribuable(self):
        """Test des calculs de totaux pour un contribuable"""
        contribuable = self.env['fiscalite.contribuable'].create({
            'partner_id': self.partner_test.id,
            'categorie_contribuable': 'particulier',
        })
        
        # Créer plusieurs avis
        avis1 = self.env['fiscalite.avis.imposition'].create({
            'contribuable_id': contribuable.id,
            'type_taxe_id': self.type_taxe_test.id,
            'montant_principal': 100000,
            'state': 'emis',
        })
        
        avis2 = self.env['fiscalite.avis.imposition'].create({
            'contribuable_id': contribuable.id,
            'type_taxe_id': self.type_taxe_test.id,
            'montant_principal': 50000,
            'state': 'emis',
        })
        
        # Créer un paiement
        paiement = self.env['fiscalite.paiement'].create({
            'contribuable_id': contribuable.id,
            'avis_imposition_id': avis1.id,
            'montant': 30000,
            'mode_paiement': 'especes',
            'state': 'valide',
        })
        
        # Forcer le recalcul
        contribuable._compute_totaux_fiscaux()
        
        self.assertEqual(contribuable.total_du, 150000)
        self.assertEqual(contribuable.total_paye, 30000)
        self.assertEqual(contribuable.solde, 120000)
    
    def test_10_integration_zones(self):
        """Test de l'intégration avec les zones fiscales"""
        contribuable = self.env['fiscalite.contribuable'].create({
            'partner_id': self.partner_test.id,
            'categorie_contribuable': 'particulier',
        })
        
        propriete = self.env['fiscalite.propriete'].create({
            'name': 'Propriété Zone Test',
            'contribuable_id': contribuable.id,
            'zone_id': self.zone_test.id,
            'type_propriete': 'local_commercial',
            'usage_principal': 'commerce',
            'surface_totale': 100,
            'valeur_locative': 500000,
        })
        
        # Le coefficient doit être appliqué selon le type d'usage
        self.assertEqual(propriete.coefficient_zone, 1.5)  # Commercial
        
        # Changer pour usage résidentiel
        propriete.usage_principal = 'habitation'
        propriete._compute_coefficient_zone()
        self.assertEqual(propriete.coefficient_zone, 1.2)  # Foncier