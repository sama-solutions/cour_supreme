# -*- coding: utf-8 -*-

import logging
from odoo import api, SUPERUSER_ID
from datetime import datetime, timedelta

_logger = logging.getLogger(__name__)


def post_init_hook(cr, registry):
    """Hook exécuté après l'installation du module Audiences"""
    _logger.info("=== Configuration post-installation du module Audiences ===")
    
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    # Configuration des types d'audiences
    _configure_audience_types(env)
    
    # Configuration des salles d'audience
    _configure_salles_audience(env)
    
    # Configuration du calendrier judiciaire
    _configure_calendrier_judiciaire(env)
    
    # Configuration des notifications
    _configure_notification_settings(env)
    
    # Configuration de la planification automatique
    _configure_planification_settings(env)
    
    # Configuration des procès-verbaux
    _configure_pv_settings(env)
    
    _logger.info("=== Installation du module Audiences terminée ===")


def _configure_audience_types(env):
    """Configure les types d'audiences par défaut"""
    _logger.info("Configuration des types d'audiences...")
    
    Config = env['cour.supreme.config']
    
    # Types d'audiences par chambre
    audience_types = {
        'civile': [
            'Audience de plaidoiries civiles',
            'Audience de mise en état civile',
            'Audience de référé civil',
            'Audience de délibéré civil',
            'Audience de prononcé civil',
        ],
        'penale': [
            'Audience de plaidoiries pénales',
            'Audience correctionnelle',
            'Audience criminelle',
            'Audience de délibéré pénal',
            'Audience de prononcé pénal',
        ],
        'administrative': [
            'Audience de plaidoiries administratives',
            'Audience de référé administratif',
            'Audience de délibéré administratif',
            'Audience de prononcé administratif',
        ],
        'constitutionnelle': [
            'Audience constitutionnelle',
            'Audience de contrôle de constitutionnalité',
            'Audience d\'exception d\'inconstitutionnalité',
            'Audience de délibéré constitutionnel',
        ],
        'electorale': [
            'Audience électorale',
            'Audience de contentieux électoral',
            'Audience de validation électorale',
            'Audience de proclamation',
        ],
        'solennelle': [
            'Audience solennelle de rentrée',
            'Audience solennelle de prestation de serment',
            'Audience solennelle de remise de décorations',
        ]
    }
    
    for chambre, types in audience_types.items():
        Config.set_param(
            f'cour_supreme.audience_types.{chambre}',
            str(types),
            'json',
            f'Types d\'audiences pour la chambre {chambre}',
            'cour_supreme_audiences'
        )
    
    # Configuration des durées par type
    durees_types = {
        'plaidoiries': 120,  # 2 heures
        'mise_en_etat': 60,  # 1 heure
        'refere': 90,        # 1h30
        'delibere': 180,     # 3 heures
        'prononce': 30,      # 30 minutes
        'solennelle': 240,   # 4 heures
    }
    
    for type_audience, duree in durees_types.items():
        Config.set_param(
            f'cour_supreme.audience.duree.{type_audience}',
            str(duree),
            'integer',
            f'Durée en minutes pour {type_audience}',
            'cour_supreme_audiences'
        )
    
    _logger.info("Types d'audiences configurés")


def _configure_salles_audience(env):
    """Configure les salles d'audience par défaut"""
    _logger.info("Configuration des salles d'audience...")
    
    Config = env['cour.supreme.config']
    
    # Configuration des salles
    salles_config = {
        'grande_salle': {
            'nom': 'Grande Salle d\'Audience',
            'capacite': 200,
            'equipements': ['sonorisation', 'video', 'climatisation', 'wifi'],
            'chambres': ['civile', 'penale', 'administrative', 'solennelle'],
            'accessible_pmr': True,
            'securite_renforcee': True,
        },
        'salle_constitutionnelle': {
            'nom': 'Salle Constitutionnelle',
            'capacite': 100,
            'equipements': ['sonorisation', 'video', 'climatisation', 'wifi', 'visioconference'],
            'chambres': ['constitutionnelle'],
            'accessible_pmr': True,
            'securite_renforcee': True,
        },
        'salle_electorale': {
            'nom': 'Salle Électorale',
            'capacite': 150,
            'equipements': ['sonorisation', 'video', 'climatisation', 'wifi', 'ecrans_multiples'],
            'chambres': ['electorale'],
            'accessible_pmr': True,
            'securite_renforcee': True,
        },
        'salle_delibere': {
            'nom': 'Salle de Délibéré',
            'capacite': 50,
            'equipements': ['climatisation', 'wifi', 'isolation_phonique'],
            'chambres': ['civile', 'penale', 'administrative', 'constitutionnelle', 'electorale'],
            'accessible_pmr': True,
            'securite_renforcee': True,
        },
        'petite_salle': {
            'nom': 'Petite Salle d\'Audience',
            'capacite': 80,
            'equipements': ['sonorisation', 'climatisation', 'wifi'],
            'chambres': ['civile', 'administrative'],
            'accessible_pmr': True,
            'securite_renforcee': False,
        }
    }
    
    for salle_key, salle_config in salles_config.items():
        Config.set_param(
            f'cour_supreme.salles.{salle_key}',
            str(salle_config),
            'json',
            f'Configuration salle {salle_config["nom"]}',
            'cour_supreme_audiences'
        )
    
    _logger.info("Salles d'audience configurées")


def _configure_calendrier_judiciaire(env):
    """Configure le calendrier judiciaire"""
    _logger.info("Configuration du calendrier judiciaire...")
    
    Config = env['cour.supreme.config']
    
    # Horaires de travail
    horaires_config = {
        'heure_debut_matin': '08:00',
        'heure_fin_matin': '12:00',
        'heure_debut_apres_midi': '14:00',
        'heure_fin_apres_midi': '18:00',
        'jours_travail': ['lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi'],
        'jours_feries_fixes': [
            '01-01',  # Nouvel An
            '04-04',  # Fête de l'Indépendance
            '05-01',  # Fête du Travail
            '08-15',  # Assomption
            '11-01',  # Toussaint
            '12-25',  # Noël
        ],
        'vacances_judiciaires': [
            {'debut': '07-15', 'fin': '09-15', 'nom': 'Vacances d\'été'},
            {'debut': '12-20', 'fin': '01-05', 'nom': 'Vacances de fin d\'année'},
        ]
    }
    
    for param_name, param_value in horaires_config.items():
        Config.set_param(
            f'cour_supreme.calendrier.{param_name}',
            str(param_value),
            'json' if isinstance(param_value, list) else 'string',
            f'Paramètre calendrier: {param_name}',
            'cour_supreme_audiences'
        )
    
    # Configuration de la planification automatique
    planification_config = {
        'delai_minimum_convocation': 15,  # jours
        'delai_maximum_planification': 90,  # jours
        'nb_max_audiences_par_jour': 4,
        'duree_pause_entre_audiences': 30,  # minutes
        'optimisation_automatique': True,
        'respect_preferences_magistrats': True,
    }
    
    for param_name, param_value in planification_config.items():
        Config.set_param(
            f'cour_supreme.planification.{param_name}',
            str(param_value),
            'boolean' if isinstance(param_value, bool) else 'integer',
            f'Paramètre planification: {param_name}',
            'cour_supreme_audiences'
        )
    
    _logger.info("Calendrier judiciaire configuré")


def _configure_notification_settings(env):
    """Configure les paramètres de notification"""
    _logger.info("Configuration des notifications...")
    
    Config = env['cour.supreme.config']
    
    # Paramètres de notification
    notification_settings = {
        'notification_automatique': True,
        'delai_notification_initiale': 15,  # jours avant audience
        'delai_rappel_1': 7,  # jours avant
        'delai_rappel_2': 2,  # jours avant
        'delai_rappel_3': 1,  # jour avant
        'notification_email': True,
        'notification_sms': True,
        'notification_courrier': True,
        'confirmation_reception': True,
    }
    
    for setting_name, setting_value in notification_settings.items():
        Config.set_param(
            f'cour_supreme.notifications.{setting_name}',
            str(setting_value).lower() if isinstance(setting_value, bool) else str(setting_value),
            'boolean' if isinstance(setting_value, bool) else 'integer',
            f'Paramètre notification: {setting_name}',
            'cour_supreme_audiences'
        )
    
    # Templates de notification par type de destinataire
    templates_notification = {
        'magistrat': {
            'objet': 'Convocation audience - {numero_dossier}',
            'message': 'Vous êtes convoqué(e) à l\'audience du {date_audience} à {heure_audience} en salle {salle}.',
        },
        'partie': {
            'objet': 'Convocation audience - Affaire {numero_dossier}',
            'message': 'Vous êtes convoqué(e) à l\'audience du {date_audience} à {heure_audience} en salle {salle} pour l\'affaire {objet_dossier}.',
        },
        'avocat': {
            'objet': 'Convocation audience - Dossier {numero_dossier}',
            'message': 'Votre client est convoqué à l\'audience du {date_audience} à {heure_audience} en salle {salle}.',
        },
        'greffier': {
            'objet': 'Audience programmée - {numero_dossier}',
            'message': 'Audience programmée le {date_audience} à {heure_audience} en salle {salle}. Préparation requise.',
        }
    }
    
    for type_destinataire, template in templates_notification.items():
        Config.set_param(
            f'cour_supreme.notifications.template.{type_destinataire}',
            str(template),
            'json',
            f'Template notification {type_destinataire}',
            'cour_supreme_audiences'
        )
    
    _logger.info("Notifications configurées")


def _configure_planification_settings(env):
    """Configure les paramètres de planification automatique"""
    _logger.info("Configuration de la planification automatique...")
    
    Config = env['cour.supreme.config']
    
    # Algorithme de planification
    algo_settings = {
        'algorithme_optimisation': 'genetic',  # genetic, greedy, constraint
        'poids_urgence': 0.4,
        'poids_delai_legal': 0.3,
        'poids_disponibilite_magistrats': 0.2,
        'poids_equilibrage_charge': 0.1,
        'iterations_max': 1000,
        'tolerance_optimisation': 0.95,
    }
    
    for setting_name, setting_value in algo_settings.items():
        Config.set_param(
            f'cour_supreme.planification.algo.{setting_name}',
            str(setting_value),
            'float' if isinstance(setting_value, float) else 'integer' if isinstance(setting_value, int) else 'string',
            f'Paramètre algorithme: {setting_name}',
            'cour_supreme_audiences'
        )
    
    # Contraintes de planification
    contraintes = {
        'max_audiences_par_magistrat_jour': 3,
        'min_pause_entre_audiences': 30,  # minutes
        'max_duree_journee_magistrat': 480,  # minutes (8h)
        'respect_specialites': True,
        'eviter_conflits_formation': True,
        'prioriser_urgences': True,
    }
    
    for contrainte_name, contrainte_value in contraintes.items():
        Config.set_param(
            f'cour_supreme.planification.contraintes.{contrainte_name}',
            str(contrainte_value).lower() if isinstance(contrainte_value, bool) else str(contrainte_value),
            'boolean' if isinstance(contrainte_value, bool) else 'integer',
            f'Contrainte planification: {contrainte_name}',
            'cour_supreme_audiences'
        )
    
    _logger.info("Planification automatique configurée")


def _configure_pv_settings(env):
    """Configure les paramètres des procès-verbaux"""
    _logger.info("Configuration des procès-verbaux...")
    
    Config = env['cour.supreme.config']
    
    # Paramètres PV
    pv_settings = {
        'generation_automatique': True,
        'signature_electronique_requise': True,
        'archivage_automatique': True,
        'indexation_automatique': True,
        'export_formats': ['pdf', 'docx', 'html'],
        'conservation_duree_ans': 30,
    }
    
    for setting_name, setting_value in pv_settings.items():
        Config.set_param(
            f'cour_supreme.pv.{setting_name}',
            str(setting_value),
            'json' if isinstance(setting_value, list) else 'boolean' if isinstance(setting_value, bool) else 'integer',
            f'Paramètre PV: {setting_name}',
            'cour_supreme_audiences'
        )
    
    # Structure des PV par type d'audience
    structures_pv = {
        'plaidoiries': [
            'en_tete_audience',
            'composition_formation',
            'parties_presentes',
            'avocats_presents',
            'deroulement_audience',
            'plaidoiries_parties',
            'cloture_debats',
            'mise_en_delibere',
            'signatures'
        ],
        'delibere': [
            'en_tete_delibere',
            'composition_formation',
            'questions_examinees',
            'deliberation',
            'decision_prise',
            'date_prononce',
            'signatures'
        ],
        'prononce': [
            'en_tete_prononce',
            'composition_formation',
            'parties_presentes',
            'lecture_decision',
            'notification_parties',
            'voies_recours',
            'signatures'
        ]
    }
    
    for type_audience, structure in structures_pv.items():
        Config.set_param(
            f'cour_supreme.pv.structure.{type_audience}',
            str(structure),
            'json',
            f'Structure PV {type_audience}',
            'cour_supreme_audiences'
        )
    
    _logger.info("Procès-verbaux configurés")