# -*- coding: utf-8 -*-

import logging
from odoo import api, SUPERUSER_ID

_logger = logging.getLogger(__name__)


def post_init_hook(cr, registry):
    """Hook exécuté après l'installation du module Délibérations"""
    _logger.info("=== Configuration post-installation du module Délibérations ===")
    
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    # Configuration des types de délibération
    _configure_deliberation_types(env)
    
    # Configuration des règles de vote
    _configure_voting_rules(env)
    
    # Configuration de la sécurité
    _configure_security_settings(env)
    
    # Configuration des notifications
    _configure_deliberation_notifications(env)
    
    _logger.info("=== Installation du module Délibérations terminée ===")


def _configure_deliberation_types(env):
    """Configure les types de délibération par défaut"""
    _logger.info("Configuration des types de délibération...")
    
    Config = env['cour.supreme.config']
    
    # Types de délibération par chambre
    deliberation_types = {
        'civile': [
            'Formation restreinte (3 magistrats)',
            'Formation élargie (5 magistrats)',
            'Formation plénière',
            'Urgence civile',
        ],
        'penale': [
            'Formation restreinte (3 magistrats)',
            'Formation élargie (5 magistrats)',
            'Formation plénière',
            'Urgence pénale',
        ],
        'administrative': [
            'Formation restreinte (3 magistrats)',
            'Formation élargie (5 magistrats)',
            'Formation plénière',
            'Urgence administrative',
        ],
        'constitutionnelle': [
            'Formation constitutionnelle (7 magistrats)',
            'Formation plénière constitutionnelle',
            'Urgence constitutionnelle',
        ],
        'electorale': [
            'Formation électorale (5 magistrats)',
            'Formation plénière électorale',
            'Urgence électorale',
        ]
    }
    
    for chambre, types in deliberation_types.items():
        Config.set_param(
            f'cour_supreme.deliberation_types.{chambre}',
            str(types),
            'json',
            f'Types de délibération pour la chambre {chambre}',
            'cour_supreme_deliberations'
        )
    
    _logger.info("Types de délibération configurés")


def _configure_voting_rules(env):
    """Configure les règles de vote par défaut"""
    _logger.info("Configuration des règles de vote...")
    
    Config = env['cour.supreme.config']
    
    # Règles de vote par type de formation
    voting_rules = {
        'formation_restreinte': {
            'nb_magistrats_requis': 3,
            'majorite_requise': 2,
            'quorum_minimum': 3,
            'president_voix_preponderante': True,
        },
        'formation_elargie': {
            'nb_magistrats_requis': 5,
            'majorite_requise': 3,
            'quorum_minimum': 4,
            'president_voix_preponderante': True,
        },
        'formation_pleniere': {
            'nb_magistrats_requis': 7,
            'majorite_requise': 4,
            'quorum_minimum': 5,
            'president_voix_preponderante': True,
        },
        'formation_constitutionnelle': {
            'nb_magistrats_requis': 7,
            'majorite_requise': 4,
            'quorum_minimum': 5,
            'president_voix_preponderante': False,
        },
        'formation_electorale': {
            'nb_magistrats_requis': 5,
            'majorite_requise': 3,
            'quorum_minimum': 4,
            'president_voix_preponderante': False,
        }
    }
    
    for formation_type, rules in voting_rules.items():
        for rule_name, rule_value in rules.items():
            Config.set_param(
                f'cour_supreme.vote.{formation_type}.{rule_name}',
                str(rule_value),
                'json' if isinstance(rule_value, (dict, list)) else ('boolean' if isinstance(rule_value, bool) else 'integer'),
                f'Règle de vote {rule_name} pour {formation_type}',
                'cour_supreme_deliberations'
            )
    
    _logger.info("Règles de vote configurées")


def _configure_security_settings(env):
    """Configure les paramètres de sécurité des délibérations"""
    _logger.info("Configuration de la sécurité des délibérations...")
    
    Config = env['cour.supreme.config']
    
    # Paramètres de sécurité
    security_settings = {
        'chiffrement_deliberations': True,
        'acces_restreint_participants': True,
        'anonymisation_votes': True,
        'duree_conservation_debats': 365,  # jours
        'niveau_confidentialite_defaut': 'secret',
        'audit_acces_deliberations': True,
        'signature_electronique_requise': True,
        'double_authentification_president': True,
    }
    
    for setting_name, setting_value in security_settings.items():
        Config.set_param(
            f'cour_supreme.deliberation.security.{setting_name}',
            str(setting_value).lower() if isinstance(setting_value, bool) else str(setting_value),
            'boolean' if isinstance(setting_value, bool) else 'integer' if isinstance(setting_value, int) else 'string',
            f'Paramètre de sécurité: {setting_name}',
            'cour_supreme_deliberations'
        )
    
    _logger.info("Sécurité des délibérations configurée")


def _configure_deliberation_notifications(env):
    """Configure les notifications pour les délibérations"""
    _logger.info("Configuration des notifications de délibération...")
    
    Config = env['cour.supreme.config']
    
    # Configuration des notifications
    notification_settings = {
        'convocation_deliberation': True,
        'rappel_deliberation': True,
        'changement_date_deliberation': True,
        'resultat_vote': True,
        'decision_finalisee': True,
        'opinion_dissidente_deposee': True,
    }
    
    for notif_type, enabled in notification_settings.items():
        Config.set_param(
            f'cour_supreme.deliberation.notification.{notif_type}',
            str(enabled).lower(),
            'boolean',
            f'Notification délibération: {notif_type}',
            'cour_supreme_deliberations'
        )
    
    # Délais de notification (heures avant la délibération)
    notification_delays = {
        'convocation_initiale': 72,    # 3 jours
        'rappel_1': 24,               # 1 jour
        'rappel_2': 2,                # 2 heures
        'rappel_urgence': 1,          # 1 heure
    }
    
    for delay_type, hours in notification_delays.items():
        Config.set_param(
            f'cour_supreme.deliberation.delai_notification.{delay_type}',
            str(hours),
            'integer',
            f'Délai de notification {delay_type} (heures)',
            'cour_supreme_deliberations'
        )
    
    _logger.info("Notifications de délibération configurées")