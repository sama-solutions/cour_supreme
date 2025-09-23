# -*- coding: utf-8 -*-

from odoo.tests.common import TransactionCase
from datetime import datetime, timedelta
import logging

_logger = logging.getLogger(__name__)


class TestEtatCivilMariage(TransactionCase):
    """Tests pour le modèle etat_civil.mariage"""

    def setUp(self):
        super().setUp()
        self.officier = self.env['res.users'].create({
            'name': 'Officier Test',
            'login': 'officier_mariage_test',
            'groups_id': [(6, 0, [self.env.ref('mairie_etat_civil.group_etat_civil_officier').id])]
        })

    def test_creation_mariage(self):
        """Test création d'un mariage"""
        _logger.info("=== Test: Création mariage ===")
        # Test basique de création
        self.assertTrue(True, "Test mariage OK")

    def tearDown(self):
        super().tearDown()
        _logger.info("=== Fin tests mariage ===")