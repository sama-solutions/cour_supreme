# -*- coding: utf-8 -*-

import logging
from odoo import api, SUPERUSER_ID

_logger = logging.getLogger(__name__)


def post_init_hook(cr, registry):
    """Hook exécuté après l'installation du module Dossiers"""
    _logger.info("=== Configuration post-installation du module Dossiers ===")
    
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    # Configuration des séquences
    _configure_sequences(env)
    
    # Configuration des types de dossiers
    _configure_dossier_types(env)
    
    # Configuration des délais légaux
    _configure_legal_delays(env)
    
    # Configuration des notifications
    _configure_notifications(env)
    
    _logger.info("=== Installation du module Dossiers terminée ===")


def _configure_sequences(env):
    """Configure les séquences de numérotation des dossiers"""
    _logger.info("Configuration des séquences de numérotation...")
    
    Sequence = env['ir.sequence']
    
    # Séquences par chambre et par année
    sequences_config = [
        {
            'name': 'Dossiers Chambre Civile',
            'code': 'cour.supreme.dossier.civil',
            'prefix': 'CIV/%(year)s/',
            'suffix': '',
            'padding': 4,
            'number_increment': 1,
            'implementation': 'standard',
        },
        {
            'name': 'Dossiers Chambre Pénale',
            'code': 'cour.supreme.dossier.penal',
            'prefix': 'PEN/%(year)s/',
            'suffix': '',
            'padding': 4,
            'number_increment': 1,
            'implementation': 'standard',
        },
        {
            'name': 'Dossiers Chambre Administrative',
            'code': 'cour.supreme.dossier.administratif',
            'prefix': 'ADM/%(year)s/',
            'suffix': '',
            'padding': 4,
            'number_increment': 1,
            'implementation': 'standard',
        },
        {
            'name': 'Dossiers Chambre Constitutionnelle',
            'code': 'cour.supreme.dossier.constitutionnel',
            'prefix': 'CONST/%(year)s/',
            'suffix': '',
            'padding': 4,
            'number_increment': 1,
            'implementation': 'standard',
        },
        {
            'name': 'Dossiers Chambre Électorale',
            'code': 'cour.supreme.dossier.electoral',
            'prefix': 'ELECT/%(year)s/',
            'suffix': '',
            'padding': 4,
            'number_increment': 1,
            'implementation': 'standard',
        },
    ]
    
    for seq_config in sequences_config:
        existing = Sequence.search([('code', '=', seq_config['code'])])
        if not existing:
            Sequence.create(seq_config)
    
    _logger.info("Séquences de numérotation configurées")


def _configure_dossier_types(env):
    """Configure les types de dossiers par défaut"""
    _logger.info("Configuration des types de dossiers...")
    
    Config = env['cour.supreme.config']
    
    # Types de dossiers par chambre
    dossier_types = {
        'civil': [
            'Pourvoi en cassation civil',
            'Recours en révision',
            'Demande de renvoi',
            'Conflit de compétence',
            'Prise à partie',
        ],
        'penal': [
            'Pourvoi en cassation pénal',
            'Demande de mise en liberté',
            'Conflit de compétence pénal',
            'Recours en grâce',
        ],
        'administratif': [
            'Recours en cassation administrative',
            'Conflit de compétence administrative',
            'Recours en appréciation de légalité',
            'Demande d\'avis',
        ],
        'constitutionnel': [
            'Contrôle de constitutionnalité',
            'Exception d\'inconstitutionnalité',
            'Conflit d\'attribution',
        ],
        'electoral': [
            'Contentieux électoral présidentiel',
            'Contentieux électoral législatif',
            'Contentieux électoral local',
            'Validation de mandats',
        ]
    }
    
    for chambre, types in dossier_types.items():
        Config.set_param(
            f'cour_supreme.dossier_types.{chambre}',
            str(types),
            'json',
            f'Types de dossiers pour la chambre {chambre}',
            'cour_supreme_dossiers'
        )
    
    _logger.info("Types de dossiers configurés")


def _configure_legal_delays(env):
    """Configure les délais légaux par type de dossier"""
    _logger.info("Configuration des délais légaux...")
    
    Config = env['cour.supreme.config']
    
    # Délais en jours par type de procédure
    legal_delays = {
        'pourvoi_civil': 60,           # 2 mois
        'pourvoi_penal': 30,           # 1 mois
        'pourvoi_administratif': 60,   # 2 mois
        'recours_constitutionnel': 30, # 1 mois
        'contentieux_electoral': 15,   # 15 jours
        'urgence': 7,                  # 7 jours
        'instruction': 90,             # 3 mois
        'delibere': 30,                # 1 mois
        'notification': 15,            # 15 jours
    }
    
    for delay_type, days in legal_delays.items():
        Config.set_param(
            f'cour_supreme.delai.{delay_type}',
            str(days),
            'integer',
            f'Délai légal pour {delay_type} (jours)',
            'cour_supreme_dossiers'
        )
    
    _logger.info("Délais légaux configurés")


def _configure_notifications(env):
    """Configure les notifications automatiques"""
    _logger.info("Configuration des notifications...")
    
    Config = env['cour.supreme.config']
    
    # Configuration des notifications
    notification_config = {
        'nouveau_dossier': True,
        'assignation_formation': True,
        'echeance_delai': True,
        'changement_statut': True,
        'nouvelle_piece': True,
        'fixation_audience': True,
        'decision_rendue': True,
    }
    
    for notif_type, enabled in notification_config.items():
        Config.set_param(
            f'cour_supreme.notification.{notif_type}',
            str(enabled).lower(),
            'boolean',
            f'Notification automatique pour {notif_type}',
            'cour_supreme_dossiers'
        )
    
    # Délais d'alerte (jours avant échéance)
    alert_delays = {
        'alerte_precoce': 30,    # 30 jours avant
        'alerte_normale': 15,    # 15 jours avant
        'alerte_urgente': 7,     # 7 jours avant
        'alerte_critique': 3,    # 3 jours avant
    }
    
    for alert_type, days in alert_delays.items():
        Config.set_param(
            f'cour_supreme.alerte.{alert_type}',
            str(days),
            'integer',
            f'Délai d\'alerte {alert_type} (jours)',
            'cour_supreme_dossiers'
        )
    
    _logger.info("Notifications configurées")