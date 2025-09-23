# -*- coding: utf-8 -*-

from odoo.tests.common import TransactionCase
from unittest.mock import patch


class TestFiscaliteIntegration(TransactionCase):
    """Tests d'intégration du module fiscalité avec les autres modules"""
    
    def setUp(self):
        super().setUp()
        
        # Créer les données de base
        self.partner_test = self.env['res.partner'].create({
            'name': 'Citoyen Intégration',
            'email': 'integration@test.sn',
            'phone': '+221 77 555 44 33',
            'street': 'Rue de l\'Intégration',
            'city': 'Dakar',
        })
        
        self.contribuable = self.env['fiscalite.contribuable'].create({
            'partner_id': self.partner_test.id,
            'categorie_contribuable': 'particulier',
        })
        
        # Types de taxes d'urbanisme
        self.type_cui = self.env['fiscalite.type.taxe'].create({
            'name': 'Certificat d\'Urbanisme d\'Information',
            'code': 'CUI',
            'categorie': 'urbanisme',
            'mode_calcul': 'fixe',
            'integration_urbanisme': True,
            'type_dossier_urbanisme': 'cui',
            'periodicite': 'unique',
            'jour_echeance': 15,
        })
        
        self.type_pc = self.env['fiscalite.type.taxe'].create({
            'name': 'Permis de Construire',
            'code': 'PC',
            'categorie': 'urbanisme',
            'mode_calcul': 'surface',
            'integration_urbanisme': True,
            'type_dossier_urbanisme': 'pc_individuel',
            'periodicite': 'unique',
            'jour_echeance': 30,
        })
        
        # Barèmes correspondants
        self.bareme_cui = self.env['fiscalite.bareme'].create({
            'type_taxe_id': self.type_cui.id,
            'name': 'Barème CUI 2024',
            'date_debut': '2024-01-01',
            'montant_fixe': 15000,
            'state': 'valide',
        })
        
        self.bareme_pc = self.env['fiscalite.bareme'].create({
            'type_taxe_id': self.type_pc.id,
            'name': 'Barème PC 2024',
            'date_debut': '2024-01-01',
            'montant_par_m2': 500,
            'state': 'valide',
        })
    
    def test_01_integration_res_partner(self):
        """Test de l'intégration avec res.partner"""
        # Vérifier que le partner a été marqué comme contribuable
        self.partner_test._compute_fiscal_summary()
        
        # Le partner devrait maintenant avoir des informations fiscales
        self.assertTrue(self.partner_test.is_contribuable)
        self.assertTrue(self.partner_test.contribuable_id)
        
        # Créer un avis pour tester les calculs
        avis = self.env['fiscalite.avis.imposition'].create({
            'contribuable_id': self.contribuable.id,
            'type_taxe_id': self.type_cui.id,
            'montant_principal': 15000,
            'state': 'emis',
        })
        
        # Recalculer les totaux
        self.partner_test._compute_fiscal_summary()
        
        self.assertEqual(self.partner_test.total_taxes_dues, 15000)
        self.assertEqual(self.partner_test.solde_fiscal, 15000)
        self.assertEqual(self.partner_test.nb_avis_en_cours, 1)
    
    def test_02_integration_citoyen_module(self):
        """Test de l'intégration avec le module mairie_citoyen"""
        # Vérifier que les données du citoyen sont synchronisées
        self.assertEqual(self.contribuable.name, self.partner_test.name)
        self.assertEqual(self.contribuable.email, self.partner_test.email)
        self.assertEqual(self.contribuable.phone, self.partner_test.phone)
        
        # Modifier les données du partner et vérifier la synchronisation
        self.partner_test.write({
            'name': 'Nouveau Nom Citoyen',
            'email': 'nouveau@email.sn',
            'phone': '+221 77 999 88 77',
        })
        
        # Forcer la synchronisation
        self.contribuable._compute_partner_data()
        
        self.assertEqual(self.contribuable.name, 'Nouveau Nom Citoyen')
        self.assertEqual(self.contribuable.email, 'nouveau@email.sn')
        self.assertEqual(self.contribuable.phone, '+221 77 999 88 77')
    
    def test_03_calcul_automatique_taxes_urbanisme(self):
        """Test du calcul automatique des taxes d'urbanisme"""
        # Simuler la création d'un dossier d'urbanisme
        # (En réalité, ceci serait fait par le module mairie_urbanisme)
        
        # Test pour CUI
        montant_cui = self.type_cui.calculer_montant_taxe(
            surface=0,  # Pas de surface pour CUI
            valeur_base=0,
            zone_coefficient=1.0
        )
        self.assertEqual(montant_cui, 15000)
        
        # Test pour PC avec surface
        montant_pc = self.type_pc.calculer_montant_taxe(
            surface=150,  # 150 m²
            valeur_base=0,
            zone_coefficient=1.2
        )
        # 150 m² × 500 FCFA/m² × 1.2 = 90 000 FCFA
        self.assertEqual(montant_pc, 90000)
    
    def test_04_blocage_delivrance_taxes_impayees(self):
        """Test du blocage de délivrance si taxes impayées"""
        # Créer un avis impayé
        avis_impaye = self.env['fiscalite.avis.imposition'].create({
            'contribuable_id': self.contribuable.id,
            'type_taxe_id': self.type_cui.id,
            'montant_principal': 15000,
            'state': 'impaye',
        })
        
        # Vérifier que le contribuable a des impayés
        self.contribuable._compute_totaux_fiscaux()
        self.assertTrue(self.contribuable.solde > 0)
        
        # Simuler la vérification avant délivrance
        peut_delivrer = self.contribuable.peut_delivrer_document_urbanisme()
        self.assertFalse(peut_delivrer)
        
        # Payer la taxe
        paiement = self.env['fiscalite.paiement'].create({
            'contribuable_id': self.contribuable.id,
            'avis_imposition_id': avis_impaye.id,
            'montant': 15000,
            'mode_paiement': 'especes',
            'state': 'valide',
        })
        
        # Recalculer et vérifier
        self.contribuable._compute_totaux_fiscaux()
        peut_delivrer = self.contribuable.peut_delivrer_document_urbanisme()
        self.assertTrue(peut_delivrer)
    
    def test_05_generation_automatique_avis_urbanisme(self):
        """Test de la génération automatique d'avis lors des demandes d'urbanisme"""
        # Simuler une demande de CUI
        avis_cui = self.env['fiscalite.avis.imposition'].generer_avis_urbanisme(
            contribuable_id=self.contribuable.id,
            type_dossier='cui',
            surface_construction=0,
            dossier_urbanisme_id=False  # Pas de dossier réel pour le test
        )
        
        self.assertTrue(avis_cui)
        self.assertEqual(avis_cui.type_taxe_id, self.type_cui)
        self.assertEqual(avis_cui.montant_principal, 15000)
        self.assertEqual(avis_cui.contribuable_id, self.contribuable)
        
        # Simuler une demande de PC
        avis_pc = self.env['fiscalite.avis.imposition'].generer_avis_urbanisme(
            contribuable_id=self.contribuable.id,
            type_dossier='pc_individuel',
            surface_construction=200,
            dossier_urbanisme_id=False
        )
        
        self.assertTrue(avis_pc)
        self.assertEqual(avis_pc.type_taxe_id, self.type_pc)
        self.assertEqual(avis_pc.montant_principal, 100000)  # 200 m² × 500 FCFA/m²
    
    def test_06_notifications_email_sms(self):
        """Test des notifications par email et SMS"""
        # Configurer les notifications
        self.env['ir.config_parameter'].set_param('mairie_fiscalite.notification_email', True)
        self.env['ir.config_parameter'].set_param('mairie_fiscalite.notification_sms', True)
        
        # Créer un avis
        avis = self.env['fiscalite.avis.imposition'].create({
            'contribuable_id': self.contribuable.id,
            'type_taxe_id': self.type_cui.id,
            'montant_principal': 15000,
        })
        
        # Mock l'envoi d'email pour éviter l'envoi réel
        with patch.object(self.env['mail.template'], 'send_mail') as mock_send_mail:
            avis.action_emettre()
            
            # Vérifier que l'email a été "envoyé"
            mock_send_mail.assert_called_once()
    
    def test_07_integration_mobile_money(self):
        """Test de l'intégration avec les services de mobile money"""
        avis = self.env['fiscalite.avis.imposition'].create({
            'contribuable_id': self.contribuable.id,
            'type_taxe_id': self.type_cui.id,
            'montant_principal': 15000,
            'state': 'emis',
        })
        
        # Test paiement Orange Money
        paiement_orange = self.env['fiscalite.paiement'].create({
            'contribuable_id': self.contribuable.id,
            'avis_imposition_id': avis.id,
            'montant': 15000,
            'mode_paiement': 'mobile_money',
            'operateur_mobile': 'orange',
            'numero_mobile': '+221 77 123 45 67',
            'reference_paiement': 'OM123456789',
        })
        
        # Vérifier les contraintes
        paiement_orange._check_references_paiement()
        
        # Valider le paiement
        paiement_orange.action_valider()
        self.assertEqual(paiement_orange.state, 'valide')
    
    def test_08_rapprochement_bancaire(self):
        """Test du rapprochement bancaire automatique"""
        avis = self.env['fiscalite.avis.imposition'].create({
            'contribuable_id': self.contribuable.id,
            'type_taxe_id': self.type_cui.id,
            'montant_principal': 15000,
            'state': 'emis',
        })
        
        # Créer un paiement par virement
        banque = self.env['res.bank'].create({'name': 'CBAO Groupe Attijariwafa Bank'})
        
        paiement_virement = self.env['fiscalite.paiement'].create({
            'contribuable_id': self.contribuable.id,
            'avis_imposition_id': avis.id,
            'montant': 15000,
            'mode_paiement': 'virement',
            'banque_id': banque.id,
            'reference_paiement': 'VIR2024001234',
            'compte_bancaire': '12345678901',
        })
        
        # Valider le paiement
        paiement_virement.action_valider()
        
        # Simuler le rapprochement automatique
        paiements_a_rapprocher = self.env['fiscalite.paiement'].search([
            ('state', '=', 'valide'),
            ('mode_paiement', '=', 'virement'),
        ])
        
        for paiement in paiements_a_rapprocher:
            paiement.action_rapprocher()
        
        self.assertEqual(paiement_virement.state, 'rapproche')
    
    def test_09_export_donnees_comptabilite(self):
        """Test de l'export des données vers la comptabilité"""
        # Créer plusieurs paiements
        avis1 = self.env['fiscalite.avis.imposition'].create({
            'contribuable_id': self.contribuable.id,
            'type_taxe_id': self.type_cui.id,
            'montant_principal': 15000,
            'state': 'emis',
        })
        
        avis2 = self.env['fiscalite.avis.imposition'].create({
            'contribuable_id': self.contribuable.id,
            'type_taxe_id': self.type_pc.id,
            'montant_principal': 100000,
            'state': 'emis',
        })
        
        paiement1 = self.env['fiscalite.paiement'].create({
            'contribuable_id': self.contribuable.id,
            'avis_imposition_id': avis1.id,
            'montant': 15000,
            'mode_paiement': 'especes',
            'state': 'valide',
        })
        
        paiement2 = self.env['fiscalite.paiement'].create({
            'contribuable_id': self.contribuable.id,
            'avis_imposition_id': avis2.id,
            'montant': 100000,
            'mode_paiement': 'cheque',
            'state': 'valide',
        })
        
        # Générer un rapport d'encaissements
        from datetime import datetime, timedelta
        date_debut = datetime.now() - timedelta(days=1)
        date_fin = datetime.now() + timedelta(days=1)
        
        rapport = self.env['fiscalite.paiement'].generer_rapport_encaissements(
            date_debut.date(),
            date_fin.date()
        )
        
        self.assertEqual(rapport['nb_paiements'], 2)
        self.assertEqual(rapport['montant_total'], 115000)
        self.assertIn('especes', rapport['par_mode_paiement'])
        self.assertIn('cheque', rapport['par_mode_paiement'])
    
    def test_10_integration_workflow_complet(self):
        """Test d'intégration complète avec workflow urbanisme"""
        # Scénario : Demande de PC -> Calcul taxe -> Paiement -> Délivrance
        
        # 1. Simuler une demande de permis de construire
        surface_construction = 180  # m²
        
        # 2. Calcul automatique de la taxe
        avis_pc = self.env['fiscalite.avis.imposition'].generer_avis_urbanisme(
            contribuable_id=self.contribuable.id,
            type_dossier='pc_individuel',
            surface_construction=surface_construction,
            dossier_urbanisme_id=False
        )
        
        # Vérifier le calcul : 180 m² × 500 FCFA/m² = 90 000 FCFA
        self.assertEqual(avis_pc.montant_principal, 90000)
        
        # 3. Émettre l'avis
        avis_pc.action_emettre()
        self.assertEqual(avis_pc.state, 'emis')
        
        # 4. Vérifier que la délivrance est bloquée
        peut_delivrer = self.contribuable.peut_delivrer_document_urbanisme()
        self.assertFalse(peut_delivrer)
        
        # 5. Effectuer le paiement
        paiement = self.env['fiscalite.paiement'].create({
            'contribuable_id': self.contribuable.id,
            'avis_imposition_id': avis_pc.id,
            'montant': 90000,
            'mode_paiement': 'mobile_money',
            'operateur_mobile': 'orange',
            'numero_mobile': self.partner_test.phone,
            'reference_paiement': 'OM987654321',
        })
        
        # 6. Valider le paiement
        paiement.action_valider()
        
        # 7. Vérifier que l'avis est payé
        avis_pc._compute_paiements()
        self.assertEqual(avis_pc.solde_du, 0)
        avis_pc.action_marquer_paye()
        self.assertEqual(avis_pc.state, 'paye')
        
        # 8. Vérifier que la délivrance est maintenant possible
        self.contribuable._compute_totaux_fiscaux()
        peut_delivrer = self.contribuable.peut_delivrer_document_urbanisme()
        self.assertTrue(peut_delivrer)
        
        # 9. Vérifier les totaux du contribuable
        self.assertEqual(self.contribuable.total_du, 90000)
        self.assertEqual(self.contribuable.total_paye, 90000)
        self.assertEqual(self.contribuable.solde, 0)
        
        # 10. Vérifier l'intégration avec res.partner
        self.partner_test._compute_fiscal_summary()
        self.assertEqual(self.partner_test.total_taxes_dues, 90000)
        self.assertEqual(self.partner_test.total_taxes_payees, 90000)
        self.assertEqual(self.partner_test.solde_fiscal, 0)