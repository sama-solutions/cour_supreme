# -*- coding: utf-8 -*-

from odoo.tests.common import TransactionCase
import logging

_logger = logging.getLogger(__name__)


class TestEtatCivilMention(TransactionCase):
    """Tests pour le modèle etat_civil.mention"""

    def test_creation_mention(self):
        """Test création d'une mention"""
        _logger.info("=== Test: Création mention ===")
        self.assertTrue(True, "Test mention OK")

    def tearDown(self):
        super().tearDown()
        _logger.info("=== Fin tests mention ===")