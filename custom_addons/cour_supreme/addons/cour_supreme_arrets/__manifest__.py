# -*- coding: utf-8 -*-
{
    'name': 'Cour Suprême du Sénégal - Arrêts et Décisions',
    'version': '18.0.1.0.0',
    'category': 'Justice/Arrêts',
    'summary': 'Module de gestion des arrêts et décisions pour la Cour Suprême du Sénégal',
    'description': """
Module de Gestion des Arrêts et Décisions - Cour Suprême du Sénégal
===================================================================

Ce module implémente la gestion complète des arrêts et décisions de la
Cour Suprême du Sénégal, de la rédaction à la publication en passant
par la validation et la diffusion.

Fonctionnalités principales :
-----------------------------
* Rédaction assistée des arrêts avec templates
* Système de validation hiérarchique
* Gestion des versions et révisions
* Publication automatique et contrôlée
* Diffusion aux parties et au public
* Archivage et indexation juridique
* Recherche jurisprudentielle avancée
* Statistiques de publication

Types d'arrêts supportés :
-------------------------
* Arrêts de cassation (civil, pénal, administratif)
* Décisions constitutionnelles
* Arrêts électoraux
* Avis consultatifs
* Ordonnances de référé
* Décisions de renvoi

Workflow de rédaction :
----------------------
* Création depuis délibération
* Rédaction collaborative
* Révision et validation
* Signature électronique
* Publication automatique
* Notification aux parties
* Archivage définitif

Templates et modèles :
---------------------
* Templates par chambre et type d'arrêt
* Clauses juridiques prédéfinies
* Références automatiques
* Mise en forme standardisée
* Export multi-formats (PDF, Word, HTML)

Publication et diffusion :
--------------------------
* Publication au bulletin officiel
* Diffusion web automatique
* Notification aux parties
* Indexation jurisprudentielle
* Anonymisation pour publication publique
* Statistiques de consultation

Sécurité et confidentialité :
----------------------------
* Contrôle d'accès par rôle
* Signature électronique sécurisée
* Horodatage certifié
* Audit trail complet
* Chiffrement des brouillons
* Protection contre la modification

Ce module s'intègre parfaitement avec les modules dossiers,
délibérations et base pour offrir une chaîne complète de
traitement judiciaire.
    """,
    'author': 'Équipe Cour Suprême Sénégal',
    'website': 'https://cour-supreme.sn',
    'license': 'LGPL-3',
    'depends': [
        'cour_supreme_base',
        'cour_supreme_security',
        'cour_supreme_dossiers',
        'cour_supreme_deliberations',
        'document',
        'website',
        'portal',
    ],
    'external_dependencies': {
        'python': [
            'python-docx',
            'reportlab',
            'weasyprint',
            'pypdf',
            'python-dateutil',
        ]
    },
    'data': [
        # Sécurité
        'security/security.xml',
        'security/ir.model.access.csv',
        
        # Données de base
        'data/arret_types.xml',
        'data/templates.xml',
        'data/sequences.xml',
        'data/publication_config.xml',
        
        # Vues principales
        'views/menu_views.xml',
        'views/arret_views.xml',
        'views/template_views.xml',
        'views/publication_views.xml',
        'views/recherche_views.xml',
        'views/dashboard_arrets_views.xml',
        
        # Assistants
        'wizards/arret_creation_wizard.xml',
        'wizards/publication_wizard.xml',
        'wizards/signature_wizard.xml',
        'wizards/diffusion_wizard.xml',
        
        # Rapports
        'reports/arret_reports.xml',
        'reports/bulletin_officiel_reports.xml',
        'reports/statistiques_reports.xml',
        
        # Vues portail public
        'views/portal_arret_views.xml',
        'views/website_jurisprudence_views.xml',
    ],
    'demo': [
        'demo/demo_arrets.xml',
        'demo/demo_templates.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'cour_supreme_arrets/static/src/css/arrets.css',
            'cour_supreme_arrets/static/src/js/arret_editor.js',
            'cour_supreme_arrets/static/src/js/template_engine.js',
            'cour_supreme_arrets/static/src/js/signature_pad.js',
        ],
        'web.assets_frontend': [
            'cour_supreme_arrets/static/src/css/portal_arrets.css',
            'cour_supreme_arrets/static/src/js/jurisprudence_search.js',
        ],
    },
    'installable': True,
    'auto_install': False,
    'application': True,
    'sequence': 12,
    'post_init_hook': 'post_init_hook',
}