# -*- coding: utf-8 -*-

import logging
from odoo import api, SUPERUSER_ID

_logger = logging.getLogger(__name__)


def pre_init_hook(cr):
    """Hook exécuté avant l'installation du module"""
    _logger.info("=== Début de l'installation du module Cour Suprême Base ===")
    
    # Vérification des prérequis
    cr.execute("SELECT version()")
    db_version = cr.fetchone()[0]
    _logger.info(f"Version PostgreSQL: {db_version}")
    
    # Création des extensions PostgreSQL nécessaires
    try:
        cr.execute("CREATE EXTENSION IF NOT EXISTS unaccent")
        cr.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
        _logger.info("Extensions PostgreSQL créées avec succès")
    except Exception as e:
        _logger.warning(f"Impossible de créer les extensions PostgreSQL: {e}")


def post_init_hook(cr, registry):
    """Hook exécuté après l'installation du module"""
    _logger.info("=== Configuration post-installation du module Cour Suprême Base ===")
    
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    # Configuration initiale du système
    _configure_system_settings(env)
    
    # Création des données de base
    _create_base_data(env)
    
    # Configuration de la sécurité
    _configure_security(env)
    
    _logger.info("=== Installation du module Cour Suprême Base terminée ===")


def uninstall_hook(cr, registry):
    """Hook exécuté lors de la désinstallation du module"""
    _logger.info("=== Désinstallation du module Cour Suprême Base ===")
    
    # Nettoyage des données spécifiques si nécessaire
    # Note: Les données métier ne doivent pas être supprimées automatiquement
    _logger.warning("Attention: Les données judiciaires sont conservées pour des raisons légales")


def _configure_system_settings(env):
    """Configure les paramètres système de base"""
    _logger.info("Configuration des paramètres système...")
    
    # Configuration de base
    config_vals = [
        {
            'key': 'cour_supreme.version',
            'value': '1.0.0',
            'type': 'string',
            'description': 'Version du système Cour Suprême',
            'module': 'cour_supreme_base'
        },
        {
            'key': 'cour_supreme.timezone',
            'value': 'Africa/Dakar',
            'type': 'string',
            'description': 'Fuseau horaire de la Cour Suprême',
            'module': 'cour_supreme_base'
        },
        {
            'key': 'cour_supreme.language',
            'value': 'fr_FR',
            'type': 'string',
            'description': 'Langue par défaut du système',
            'module': 'cour_supreme_base'
        },
        {
            'key': 'cour_supreme.audit_enabled',
            'value': 'true',
            'type': 'boolean',
            'description': 'Activation de l\'audit trail',
            'module': 'cour_supreme_base'
        },
        {
            'key': 'cour_supreme.encryption_enabled',
            'value': 'true',
            'type': 'boolean',
            'description': 'Activation du chiffrement des données sensibles',
            'module': 'cour_supreme_base'
        }
    ]
    
    Config = env['cour.supreme.config']
    for config in config_vals:
        existing = Config.search([('key', '=', config['key'])])
        if not existing:
            Config.create(config)
            _logger.info(f"Configuration créée: {config['key']}")


def _create_base_data(env):
    """Crée les données de base nécessaires"""
    _logger.info("Création des données de base...")
    
    # Les données seront créées via les fichiers XML
    # Cette fonction peut être utilisée pour des données dynamiques
    pass


def _configure_security(env):
    """Configure les paramètres de sécurité"""
    _logger.info("Configuration de la sécurité...")
    
    # Configuration des paramètres de sécurité Odoo
    IrConfigParameter = env['ir.config_parameter']
    
    security_params = [
        ('auth_session_timeout', '28800'),  # 8 heures
        ('auth_password_policy', 'strong'),
        ('database.secret', env['ir.config_parameter'].get_param('database.secret') or 'cour_supreme_secret_key'),
    ]
    
    for param, value in security_params:
        IrConfigParameter.set_param(param, value)
        _logger.info(f"Paramètre de sécurité configuré: {param}")