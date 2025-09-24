# -*- coding: utf-8 -*-

import logging
from odoo import api, SUPERUSER_ID

_logger = logging.getLogger(__name__)


def post_init_hook(cr, registry):
    """Hook exécuté après l'installation du module Arrêts"""
    _logger.info("=== Configuration post-installation du module Arrêts ===")
    
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    # Configuration des types d'arrêts
    _configure_arret_types(env)
    
    # Configuration des templates
    _configure_templates(env)
    
    # Configuration de la publication
    _configure_publication_settings(env)
    
    # Configuration de la signature électronique
    _configure_signature_settings(env)
    
    # Configuration de la recherche jurisprudentielle
    _configure_search_settings(env)
    
    _logger.info("=== Installation du module Arrêts terminée ===")


def _configure_arret_types(env):
    """Configure les types d'arrêts par défaut"""
    _logger.info("Configuration des types d'arrêts...")
    
    Config = env['cour.supreme.config']
    
    # Types d'arrêts par chambre
    arret_types = {
        'civile': [
            'Arrêt de cassation civil',
            'Arrêt de rejet',
            'Arrêt de cassation partielle',
            'Arrêt de cassation sans renvoi',
            'Arrêt de cassation avec renvoi',
            'Arrêt de non-lieu à cassation',
        ],
        'penale': [
            'Arrêt de cassation pénal',
            'Arrêt de rejet pénal',
            'Arrêt de cassation partielle pénale',
            'Arrêt d\'annulation',
            'Arrêt de renvoi après cassation',
        ],
        'administrative': [
            'Arrêt de cassation administrative',
            'Arrêt de rejet administratif',
            'Arrêt d\'annulation administrative',
            'Arrêt de renvoi administratif',
            'Avis consultatif',
        ],
        'constitutionnelle': [
            'Décision de conformité',
            'Décision de non-conformité',
            'Décision d\'irrecevabilité',
            'Avis constitutionnel',
            'Décision d\'exception d\'inconstitutionnalité',
        ],
        'electorale': [
            'Arrêt électoral',
            'Décision de validation',
            'Décision d\'annulation électorale',
            'Proclamation de résultats',
            'Décision de contentieux électoral',
        ]
    }
    
    for chambre, types in arret_types.items():
        Config.set_param(
            f'cour_supreme.arret_types.{chambre}',
            str(types),
            'json',
            f'Types d\'arrêts pour la chambre {chambre}',
            'cour_supreme_arrets'
        )
    
    _logger.info("Types d'arrêts configurés")


def _configure_templates(env):
    """Configure les templates d'arrêts par défaut"""
    _logger.info("Configuration des templates d'arrêts...")
    
    Config = env['cour.supreme.config']
    
    # Templates de base par type d'arrêt
    templates_config = {
        'arret_cassation_civil': {
            'nom': 'Arrêt de cassation civil',
            'structure': [
                'en_tete_cour',
                'formation_jugement',
                'parties',
                'expose_faits',
                'moyens_cassation',
                'motivation',
                'dispositif',
                'signatures'
            ],
            'clauses_type': [
                'Attendu que...',
                'Considérant que...',
                'Mais attendu que...',
                'Par ces motifs...',
                'CASSE ET ANNULE...'
            ]
        },
        'arret_rejet': {
            'nom': 'Arrêt de rejet',
            'structure': [
                'en_tete_cour',
                'formation_jugement',
                'parties',
                'expose_faits',
                'moyens_cassation',
                'motivation_rejet',
                'dispositif_rejet',
                'signatures'
            ],
            'clauses_type': [
                'Attendu que...',
                'Considérant que...',
                'Attendu qu\'il résulte...',
                'Par ces motifs...',
                'REJETTE le pourvoi...'
            ]
        },
        'decision_constitutionnelle': {
            'nom': 'Décision constitutionnelle',
            'structure': [
                'en_tete_conseil',
                'formation_constitutionnelle',
                'saisine',
                'expose_question',
                'motivation_constitutionnelle',
                'dispositif_constitutionnel',
                'signatures_conseil'
            ],
            'clauses_type': [
                'Vu la Constitution...',
                'Vu la loi organique...',
                'Considérant que...',
                'Le Conseil constitutionnel décide...'
            ]
        }
    }
    
    for template_key, template_config in templates_config.items():
        Config.set_param(
            f'cour_supreme.templates.{template_key}',
            str(template_config),
            'json',
            f'Template {template_config["nom"]}',
            'cour_supreme_arrets'
        )
    
    _logger.info("Templates d'arrêts configurés")


def _configure_publication_settings(env):
    """Configure les paramètres de publication"""
    _logger.info("Configuration des paramètres de publication...")
    
    Config = env['cour.supreme.config']
    
    # Paramètres de publication
    publication_settings = {
        'publication_automatique': True,
        'delai_publication_jours': 15,
        'anonymisation_automatique': True,
        'publication_bulletin_officiel': True,
        'publication_site_web': True,
        'notification_parties': True,
        'indexation_automatique': True,
        'archivage_automatique': True,
    }
    
    for setting_name, setting_value in publication_settings.items():
        Config.set_param(
            f'cour_supreme.publication.{setting_name}',
            str(setting_value).lower() if isinstance(setting_value, bool) else str(setting_value),
            'boolean' if isinstance(setting_value, bool) else 'integer' if isinstance(setting_value, int) else 'string',
            f'Paramètre de publication: {setting_name}',
            'cour_supreme_arrets'
        )
    
    # Configuration des formats de publication
    formats_publication = {
        'pdf': True,
        'html': True,
        'docx': False,
        'txt': False,
        'xml': True,
    }
    
    for format_name, enabled in formats_publication.items():
        Config.set_param(
            f'cour_supreme.publication.format.{format_name}',
            str(enabled).lower(),
            'boolean',
            f'Format de publication: {format_name}',
            'cour_supreme_arrets'
        )
    
    _logger.info("Paramètres de publication configurés")


def _configure_signature_settings(env):
    """Configure les paramètres de signature électronique"""
    _logger.info("Configuration de la signature électronique...")
    
    Config = env['cour.supreme.config']
    
    # Paramètres de signature
    signature_settings = {
        'signature_electronique_requise': True,
        'double_signature_president': True,
        'horodatage_certifie': True,
        'verification_identite': True,
        'conservation_signatures': True,
        'audit_signatures': True,
    }
    
    for setting_name, setting_value in signature_settings.items():
        Config.set_param(
            f'cour_supreme.signature.{setting_name}',
            str(setting_value).lower(),
            'boolean',
            f'Paramètre de signature: {setting_name}',
            'cour_supreme_arrets'
        )
    
    # Configuration des niveaux de signature requis
    signature_levels = {
        'arret_cassation': ['rapporteur', 'president_formation', 'greffier'],
        'arret_rejet': ['rapporteur', 'president_formation', 'greffier'],
        'decision_constitutionnelle': ['rapporteur', 'president_conseil', 'greffier_chef'],
        'avis_consultatif': ['rapporteur', 'president_formation'],
    }
    
    for arret_type, signataires in signature_levels.items():
        Config.set_param(
            f'cour_supreme.signature.niveaux.{arret_type}',
            str(signataires),
            'json',
            f'Niveaux de signature pour {arret_type}',
            'cour_supreme_arrets'
        )
    
    _logger.info("Signature électronique configurée")


def _configure_search_settings(env):
    """Configure les paramètres de recherche jurisprudentielle"""
    _logger.info("Configuration de la recherche jurisprudentielle...")
    
    Config = env['cour.supreme.config']
    
    # Paramètres de recherche
    search_settings = {
        'indexation_full_text': True,
        'recherche_semantique': True,
        'suggestions_automatiques': True,
        'historique_recherches': True,
        'export_resultats': True,
        'statistiques_recherche': True,
    }
    
    for setting_name, setting_value in search_settings.items():
        Config.set_param(
            f'cour_supreme.recherche.{setting_name}',
            str(setting_value).lower(),
            'boolean',
            f'Paramètre de recherche: {setting_name}',
            'cour_supreme_arrets'
        )
    
    # Configuration des champs indexés
    indexed_fields = [
        'numero_arret',
        'date_arret',
        'chambre',
        'formation',
        'parties',
        'mots_cles',
        'resume',
        'dispositif',
        'references_juridiques',
    ]
    
    Config.set_param(
        'cour_supreme.recherche.champs_indexes',
        str(indexed_fields),
        'json',
        'Champs indexés pour la recherche',
        'cour_supreme_arrets'
    )
    
    # Configuration des filtres de recherche
    search_filters = {
        'par_chambre': True,
        'par_date': True,
        'par_type_arret': True,
        'par_formation': True,
        'par_magistrat': True,
        'par_mots_cles': True,
        'par_parties': True,
    }
    
    for filter_name, enabled in search_filters.items():
        Config.set_param(
            f'cour_supreme.recherche.filtre.{filter_name}',
            str(enabled).lower(),
            'boolean',
            f'Filtre de recherche: {filter_name}',
            'cour_supreme_arrets'
        )
    
    _logger.info("Recherche jurisprudentielle configurée")