# -*- coding: utf-8 -*-

from odoo.tests.common import TransactionCase
from datetime import datetime, timedelta


class TestFiscaliteRapports(TransactionCase):
    
    def setUp(self):
        super().setUp()
        
        # Creer un contribuable de test
        self.contribuable = self.env['fiscalite.contribuable'].create({
            'name': 'Test Contribuable Rapports',
            'numero_fiscal': 'TEST-RAPPORT-001',
            'categorie_contribuable': 'particulier',
            'email': 'test.rapport@example.com',
            'phone': '+221701234567',
        })
        
        # Creer un type de taxe
        self.type_taxe = self.env['fiscalite.type.taxe'].create({
            'name': 'Test Taxe Rapport',
            'code': 'TTR',
            'categorie': 'fonciere',
            'mode_calcul': 'fixe',
        })
        
        # Creer un bareme
        self.bareme = self.env['fiscalite.bareme'].create({
            'name': 'Bareme Test Rapport',
            'type_taxe_id': self.type_taxe.id,
            'montant_fixe': 50000,
            'date_debut': datetime.now().date(),
        })
        
        self.type_taxe.bareme_actuel_id = self.bareme.id
        
        # Creer un avis d'imposition
        self.avis = self.env['fiscalite.avis.imposition'].create({
            'contribuable_id': self.contribuable.id,
            'type_taxe_id': self.type_taxe.id,
            'exercice_fiscal': str(datetime.now().year),
            'date_emission': datetime.now().date(),
            'date_echeance': datetime.now().date() + timedelta(days=30),
            'montant_principal': 50000,
        })
        
        # Creer un paiement
        self.paiement = self.env['fiscalite.paiement'].create({
            'contribuable_id': self.contribuable.id,
            'avis_imposition_id': self.avis.id,
            'montant': 25000,
            'mode_paiement': 'especes',
            'date_paiement': datetime.now().date(),
        })

    def test_rapport_quittance_paiement(self):
        """Test du rapport de quittance de paiement"""
        # Valider le paiement
        self.paiement.action_valider()
        
        # Generer le rapport
        report = self.env['report.mairie_fiscalite.report_quittance_paiement']
        data = report._get_report_values([self.paiement.id])
        
        # Verifications
        self.assertIn('docs', data)
        self.assertIn('municipalite', data)
        self.assertIn('quittances', data)
        self.assertEqual(len(data['docs']), 1)
        self.assertEqual(data['docs'][0].id, self.paiement.id)

    def test_rapport_avis_imposition(self):
        """Test du rapport d'avis d'imposition"""
        # Emettre l'avis
        self.avis.action_emettre()
        
        # Generer le rapport
        report = self.env['report.mairie_fiscalite.report_avis_imposition']
        data = report._get_report_values([self.avis.id])
        
        # Verifications
        self.assertIn('docs', data)
        self.assertIn('municipalite', data)
        self.assertIn('avis_data', data)
        self.assertEqual(len(data['docs']), 1)
        self.assertEqual(data['docs'][0].id, self.avis.id)

    def test_rapport_role_imposition(self):
        """Test du rapport de role d'imposition"""
        # Emettre l'avis
        self.avis.action_emettre()
        
        # Generer le rapport
        report = self.env['report.mairie_fiscalite.report_role_imposition']
        data = report._get_report_values([self.avis.id])
        
        # Verifications
        self.assertIn('docs', data)
        self.assertIn('municipalite', data)
        self.assertIn('role_data', data)
        self.assertIn('statistiques', data)
        self.assertEqual(len(data['docs']), 1)

    def test_rapport_certificat_fiscal(self):
        """Test du rapport de certificat fiscal"""
        # Generer le rapport
        report = self.env['report.mairie_fiscalite.report_certificat_fiscal']
        data = report._get_report_values([self.contribuable.id])
        
        # Verifications
        self.assertIn('docs', data)
        self.assertIn('municipalite', data)
        self.assertIn('certificats', data)
        self.assertEqual(len(data['docs']), 1)
        self.assertEqual(data['docs'][0].id, self.contribuable.id)

    def test_rapport_etat_recouvrement(self):
        """Test du rapport d'etat de recouvrement"""
        # Emettre l'avis
        self.avis.action_emettre()
        
        # Generer le rapport avec donnees
        report = self.env['report.mairie_fiscalite.report_etat_recouvrement']
        data_config = {
            'date_debut': datetime.now().date().replace(month=1, day=1),
            'date_fin': datetime.now().date(),
            'type_taxe_ids': [self.type_taxe.id],
        }
        data = report._get_report_values([], data_config)
        
        # Verifications
        self.assertIn('municipalite', data)
        self.assertIn('stats_par_taxe', data)
        self.assertIn('statistiques', data)
        self.assertTrue(len(data['stats_par_taxe']) >= 0)

    def test_montant_en_lettres(self):
        """Test de la conversion montant en lettres"""
        report = self.env['report.mairie_fiscalite.report_quittance_paiement']
        
        # Test de differents montants
        self.assertEqual(report._montant_en_lettres(0), "Zero franc CFA")
        self.assertIn("franc", report._montant_en_lettres(500))
        self.assertIn("mille", report._montant_en_lettres(5000))
        self.assertIn("franc", report._montant_en_lettres(50000))

    def test_actions_rapports_existent(self):
        """Test que toutes les actions de rapport existent"""
        actions_rapports = [
            'mairie_fiscalite.action_report_quittance_paiement',
            'mairie_fiscalite.action_report_avis_imposition',
            'mairie_fiscalite.action_report_role_imposition',
            'mairie_fiscalite.action_report_etat_recouvrement',
            'mairie_fiscalite.action_report_certificat_fiscal',
        ]
        
        for action_xml_id in actions_rapports:
            action = self.env.ref(action_xml_id, raise_if_not_found=False)
            self.assertTrue(action, f"Action de rapport {action_xml_id} non trouvee")
            self.assertEqual(action._name, 'ir.actions.report')

    def test_templates_rapports_existent(self):
        """Test que tous les templates de rapport existent"""
        templates = [
            'mairie_fiscalite.report_quittance_paiement',
            'mairie_fiscalite.report_avis_imposition',
        ]
        
        for template_xml_id in templates:
            template = self.env.ref(template_xml_id, raise_if_not_found=False)
            self.assertTrue(template, f"Template {template_xml_id} non trouve")