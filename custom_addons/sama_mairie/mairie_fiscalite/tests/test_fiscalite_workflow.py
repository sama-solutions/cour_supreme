# -*- coding: utf-8 -*-

from odoo.tests.common import TransactionCase
from odoo.exceptions import UserError
from datetime import datetime, timedelta


class TestFiscaliteWorkflow(TransactionCase):
    """Tests des workflows du module fiscalité"""
    
    def setUp(self):
        super().setUp()
        
        # Créer les données de base
        self.partner_test = self.env['res.partner'].create({
            'name': 'Contribuable Workflow',
            'email': 'workflow@fiscalite.sn',
            'phone': '+221 77 987 65 43',
        })
        
        self.contribuable = self.env['fiscalite.contribuable'].create({
            'partner_id': self.partner_test.id,
            'categorie_contribuable': 'particulier',
            'statut_fiscal': 'actif',
        })
        
        self.type_taxe = self.env['fiscalite.type.taxe'].create({
            'name': 'Taxe Workflow',
            'code': 'TW',
            'categorie': 'fonciere',
            'mode_calcul': 'fixe',
            'periodicite': 'annuelle',
            'jour_echeance': 30,
        })
        
        self.bareme = self.env['fiscalite.bareme'].create({
            'type_taxe_id': self.type_taxe.id,
            'name': 'Barème Workflow 2024',
            'date_debut': datetime.now().strftime('%Y-01-01'),
            'montant_fixe': 75000,
            'state': 'valide',
        })
    
    def test_01_workflow_avis_imposition(self):
        """Test du workflow complet d'un avis d'imposition"""
        # 1. Création en brouillon
        avis = self.env['fiscalite.avis.imposition'].create({
            'contribuable_id': self.contribuable.id,
            'type_taxe_id': self.type_taxe.id,
            'montant_principal': 75000,
        })
        
        self.assertEqual(avis.state, 'brouillon')
        self.assertEqual(avis.montant_total, 75000)
        
        # 2. Émission de l'avis
        avis.action_emettre()
        self.assertEqual(avis.state, 'emis')
        self.assertTrue(avis.date_emission_effective)
        self.assertTrue(avis.user_emission_id)
        
        # 3. Vérifier qu'on ne peut pas émettre deux fois
        with self.assertRaises(UserError):
            avis.action_emettre()
        
        # 4. Créer un paiement partiel
        paiement1 = self.env['fiscalite.paiement'].create({
            'contribuable_id': self.contribuable.id,
            'avis_imposition_id': avis.id,
            'montant': 30000,
            'mode_paiement': 'especes',
        })
        
        # 5. Valider le paiement
        paiement1.action_valider()
        self.assertEqual(paiement1.state, 'valide')
        
        # 6. Vérifier que l'avis n'est pas encore payé
        avis._compute_paiements()
        self.assertEqual(avis.montant_paye, 30000)
        self.assertEqual(avis.solde_du, 45000)
        self.assertNotEqual(avis.state, 'paye')
        
        # 7. Paiement du solde
        paiement2 = self.env['fiscalite.paiement'].create({
            'contribuable_id': self.contribuable.id,
            'avis_imposition_id': avis.id,
            'montant': 45000,
            'mode_paiement': 'cheque',
            'reference_paiement': 'CHQ123456',
            'banque_id': self.env['res.bank'].create({'name': 'Banque Test'}).id,
        })
        
        paiement2.action_valider()
        
        # 8. Vérifier que l'avis est maintenant payé
        avis._compute_paiements()
        self.assertEqual(avis.solde_du, 0)
        avis.action_marquer_paye()
        self.assertEqual(avis.state, 'paye')
    
    def test_02_workflow_relances(self):
        """Test du workflow des relances"""
        # Créer un avis en retard
        date_passee = datetime.now() - timedelta(days=40)
        avis = self.env['fiscalite.avis.imposition'].create({
            'contribuable_id': self.contribuable.id,
            'type_taxe_id': self.type_taxe.id,
            'montant_principal': 75000,
            'date_emission': date_passee.strftime('%Y-%m-%d'),
            'date_echeance': (date_passee + timedelta(days=30)).strftime('%Y-%m-%d'),
            'state': 'emis',
        })
        
        # Marquer comme impayé
        avis.action_marquer_impaye()
        self.assertEqual(avis.state, 'impaye')
        
        # 1. Créer une relance amiable
        relance = self.env['fiscalite.relance'].create({
            'contribuable_id': self.contribuable.id,
            'avis_imposition_id': avis.id,
            'type_relance': 'amiable',
            'mode_envoi': 'email',
            'objet': 'Relance de paiement',
            'message': 'Veuillez régulariser votre situation.',
        })
        
        self.assertEqual(relance.state, 'brouillon')
        self.assertTrue(relance.name)
        
        # 2. Envoyer la relance
        relance.action_envoyer()
        self.assertEqual(relance.state, 'envoye')
        self.assertTrue(relance.date_envoi)
        self.assertTrue(relance.user_envoi_id)
        
        # 3. Marquer accusé de réception
        relance.action_accuse_reception()
        self.assertEqual(relance.state, 'accuse_reception')
        self.assertTrue(relance.date_accuse_reception)
        
        # 4. Marquer réponse reçue
        relance.reponse_contribuable = "Je vais payer dans 15 jours"
        relance.action_reponse_recue()
        self.assertEqual(relance.state, 'reponse_recue')
        self.assertTrue(relance.date_reponse)
    
    def test_03_workflow_exonerations(self):
        """Test du workflow des exonérations"""
        # 1. Créer une exonération
        exoneration = self.env['fiscalite.exoneration'].create({
            'name': 'Exonération Handicap',
            'contribuable_id': self.contribuable.id,
            'type_exoneration': 'partielle',
            'motif_exoneration': 'handicap',
            'pourcentage_exoneration': 50.0,
            'date_debut': datetime.now().strftime('%Y-%m-%d'),
            'date_fin': (datetime.now() + timedelta(days=365)).strftime('%Y-%m-%d'),
            'toutes_taxes': True,
        })
        
        self.assertEqual(exoneration.state, 'brouillon')
        
        # 2. Valider l'exonération
        exoneration.action_valider()
        self.assertEqual(exoneration.state, 'validee')
        self.assertTrue(exoneration.date_validation)
        self.assertTrue(exoneration.user_validation_id)
        
        # 3. Vérifier que l'exonération est valide
        exoneration._compute_est_valide()
        self.assertTrue(exoneration.est_valide)
        
        # 4. Créer un avis et vérifier l'application de l'exonération
        avis = self.env['fiscalite.avis.imposition'].create({
            'contribuable_id': self.contribuable.id,
            'type_taxe_id': self.type_taxe.id,
            'montant_principal': 100000,
        })
        
        # Forcer le recalcul des exonérations
        avis._compute_exonerations()
        self.assertEqual(avis.montant_exoneration, 50000)  # 50% de 100000
        self.assertEqual(avis.montant_total, 50000)  # 100000 - 50000
    
    def test_04_workflow_paiement_validation(self):
        """Test du workflow de validation des paiements"""
        avis = self.env['fiscalite.avis.imposition'].create({
            'contribuable_id': self.contribuable.id,
            'type_taxe_id': self.type_taxe.id,
            'montant_principal': 75000,
            'state': 'emis',
        })
        
        # 1. Créer un paiement par chèque
        paiement = self.env['fiscalite.paiement'].create({
            'contribuable_id': self.contribuable.id,
            'avis_imposition_id': avis.id,
            'montant': 75000,
            'mode_paiement': 'cheque',
            'reference_paiement': 'CHQ789012',
            'banque_id': self.env['res.bank'].create({'name': 'CBAO'}).id,
        })
        
        self.assertEqual(paiement.state, 'brouillon')
        
        # 2. Valider le paiement
        paiement.action_valider()
        self.assertEqual(paiement.state, 'valide')
        self.assertTrue(paiement.date_validation)
        
        # 3. Rapprocher le paiement (confirmation bancaire)
        paiement.action_rapprocher()
        self.assertEqual(paiement.state, 'rapproche')
        self.assertTrue(paiement.date_rapprochement)
        
        # 4. Vérifier qu'on ne peut plus annuler un paiement rapproché
        with self.assertRaises(UserError):
            paiement.action_annuler()
    
    def test_05_workflow_contentieux(self):
        """Test du workflow de contentieux"""
        # Créer un avis très en retard
        date_tres_passee = datetime.now() - timedelta(days=90)
        avis = self.env['fiscalite.avis.imposition'].create({
            'contribuable_id': self.contribuable.id,
            'type_taxe_id': self.type_taxe.id,
            'montant_principal': 150000,
            'date_emission': date_tres_passee.strftime('%Y-%m-%d'),
            'date_echeance': (date_tres_passee + timedelta(days=30)).strftime('%Y-%m-%d'),
            'state': 'emis',
        })
        
        # 1. Marquer comme impayé
        avis.action_marquer_impaye()
        self.assertEqual(avis.state, 'impaye')
        
        # 2. Passer en contentieux
        avis.action_contentieux()
        self.assertEqual(avis.state, 'contentieux')
        
        # 3. Créer une relance contentieux
        relance_contentieux = self.env['fiscalite.relance'].create({
            'contribuable_id': self.contribuable.id,
            'avis_imposition_id': avis.id,
            'type_relance': 'contentieux',
            'mode_envoi': 'huissier',
            'objet': 'Procédure de contentieux',
            'message': 'Mise en demeure de payer sous 8 jours.',
            'frais_huissier': 25000,
        })
        
        relance_contentieux.action_envoyer()
        self.assertEqual(relance_contentieux.state, 'envoye')
    
    def test_06_workflow_bareme_validation(self):
        """Test du workflow de validation des barèmes"""
        # 1. Créer un nouveau barème
        nouveau_bareme = self.env['fiscalite.bareme'].create({
            'type_taxe_id': self.type_taxe.id,
            'name': 'Nouveau Barème 2025',
            'date_debut': (datetime.now() + timedelta(days=365)).strftime('%Y-01-01'),
            'montant_fixe': 80000,
        })
        
        self.assertEqual(nouveau_bareme.state, 'brouillon')
        
        # 2. Valider le barème
        nouveau_bareme.action_valider()
        self.assertEqual(nouveau_bareme.state, 'valide')
        self.assertTrue(nouveau_bareme.date_validation)
        
        # 3. Vérifier qu'on ne peut pas valider deux fois
        with self.assertRaises(UserError):
            nouveau_bareme.action_valider()
        
        # 4. Archiver l'ancien barème
        self.bareme.action_archiver()
        self.assertEqual(self.bareme.state, 'archive')
    
    def test_07_workflow_contribuable_statuts(self):
        """Test des changements de statut des contribuables"""
        # 1. Contribuable actif par défaut
        self.assertEqual(self.contribuable.statut_fiscal, 'actif')
        
        # 2. Suspendre le contribuable
        self.contribuable.action_suspendre()
        self.assertEqual(self.contribuable.statut_fiscal, 'suspendu')
        
        # 3. Réactiver le contribuable
        self.contribuable.action_reactiver()
        self.assertEqual(self.contribuable.statut_fiscal, 'actif')
        
        # 4. Radier le contribuable
        self.contribuable.action_radier()
        self.assertEqual(self.contribuable.statut_fiscal, 'radie')
    
    def test_08_workflow_generation_automatique(self):
        """Test de la génération automatique d'avis"""
        # Créer une propriété pour déclencher le calcul automatique
        zone = self.env['fiscalite.zone'].create({
            'name': 'Zone Auto',
            'code': 'ZA',
            'type_zone': 'residentiel',
            'coefficient_foncier': 1.0,
        })
        
        propriete = self.env['fiscalite.propriete'].create({
            'name': 'Propriété Auto',
            'contribuable_id': self.contribuable.id,
            'zone_id': zone.id,
            'type_propriete': 'maison_individuelle',
            'surface_totale': 300,
            'valeur_locative': 800000,
        })
        
        # Simuler la génération automatique d'avis
        avis_generes = self.env['fiscalite.avis.imposition'].generer_avis_automatiques(
            type_taxe_ids=[self.type_taxe.id],
            contribuable_ids=[self.contribuable.id]
        )
        
        self.assertTrue(len(avis_generes) > 0)
        avis = avis_generes[0]
        self.assertEqual(avis.contribuable_id, self.contribuable)
        self.assertEqual(avis.type_taxe_id, self.type_taxe)
    
    def test_09_workflow_relances_automatiques(self):
        """Test de la génération automatique de relances"""
        # Créer plusieurs avis en retard
        for i in range(3):
            date_retard = datetime.now() - timedelta(days=20 + i*10)
            avis = self.env['fiscalite.avis.imposition'].create({
                'contribuable_id': self.contribuable.id,
                'type_taxe_id': self.type_taxe.id,
                'montant_principal': 50000 + i*10000,
                'date_emission': date_retard.strftime('%Y-%m-%d'),
                'date_echeance': (date_retard + timedelta(days=15)).strftime('%Y-%m-%d'),
                'state': 'emis',
            })
            avis.action_marquer_impaye()
        
        # Générer les relances automatiques
        relances_generees = self.env['fiscalite.relance'].generer_relances_automatiques()
        
        # Vérifier qu'au moins une relance a été générée
        self.assertTrue(len(relances_generees) > 0)
    
    def test_10_workflow_integration_complete(self):
        """Test d'intégration complète du workflow"""
        # Scénario complet : Contribuable -> Propriété -> Avis -> Paiement -> Relance
        
        # 1. Créer une zone et une propriété
        zone = self.env['fiscalite.zone'].create({
            'name': 'Zone Intégration',
            'code': 'ZI',
            'type_zone': 'commercial',
            'coefficient_commercial': 1.8,
        })
        
        propriete = self.env['fiscalite.propriete'].create({
            'name': 'Propriété Intégration',
            'contribuable_id': self.contribuable.id,
            'zone_id': zone.id,
            'type_propriete': 'local_commercial',
            'usage_principal': 'commerce',
            'surface_totale': 150,
            'valeur_locative': 1200000,
        })
        
        # 2. Créer un avis d'imposition
        avis = self.env['fiscalite.avis.imposition'].create({
            'contribuable_id': self.contribuable.id,
            'type_taxe_id': self.type_taxe.id,
            'montant_principal': 120000,
        })
        
        # 3. Émettre l'avis
        avis.action_emettre()
        
        # 4. Créer un paiement partiel
        paiement = self.env['fiscalite.paiement'].create({
            'contribuable_id': self.contribuable.id,
            'avis_imposition_id': avis.id,
            'montant': 80000,
            'mode_paiement': 'virement',
            'reference_paiement': 'VIR123456',
        })
        
        # 5. Valider le paiement
        paiement.action_valider()
        
        # 6. Créer une relance pour le solde
        relance = self.env['fiscalite.relance'].create({
            'contribuable_id': self.contribuable.id,
            'avis_imposition_id': avis.id,
            'type_relance': 'amiable',
            'mode_envoi': 'email',
            'objet': 'Solde restant à payer',
            'message': f'Il reste {avis.solde_du} FCFA à payer.',
        })
        
        # 7. Envoyer la relance
        relance.action_envoyer()
        
        # 8. Vérifications finales
        self.assertEqual(avis.state, 'emis')
        self.assertEqual(avis.montant_paye, 80000)
        self.assertEqual(avis.solde_du, 40000)
        self.assertEqual(paiement.state, 'valide')
        self.assertEqual(relance.state, 'envoye')
        
        # 9. Vérifier les totaux du contribuable
        self.contribuable._compute_totaux_fiscaux()
        self.assertEqual(self.contribuable.total_du, 120000)
        self.assertEqual(self.contribuable.total_paye, 80000)
        self.assertEqual(self.contribuable.solde, 40000)