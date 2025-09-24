# -*- coding: utf-8 -*-
{
    'name': 'Cour Suprême du Sénégal - Délibérations',
    'version': '18.0.1.0.0',
    'category': 'Justice/Délibérations',
    'summary': 'Module de gestion des délibérations pour la Cour Suprême du Sénégal',
    'description': """
Module de Gestion des Délibérations - Cour Suprême du Sénégal
=============================================================

Ce module implémente le système de délibérations collégiales pour la
Cour Suprême du Sénégal, permettant la gestion complète du processus
de prise de décision judiciaire.

Fonctionnalités principales :
-----------------------------
* Gestion des séances de délibéré
* Processus de vote structuré
* Opinions majoritaires et dissidentes
* Gestion des abstentions et empêchements
* Procès-verbaux de délibération
* Confidentialité et sécurité des débats
* Workflow de validation des décisions
* Historique complet des délibérations

Types de délibérations :
-----------------------
* Délibérations de formation restreinte
* Délibérations de formation plénière
* Délibérations d'urgence
* Délibérations constitutionnelles
* Délibérations électorales

Processus de délibération :
--------------------------
* Convocation des magistrats
* Présentation du rapport
* Débats et discussions
* Vote sur les questions de droit
* Rédaction de la décision
* Validation et signature
* Archivage sécurisé

Sécurité et confidentialité :
----------------------------
* Chiffrement des débats
* Accès restreint aux participants
* Traçabilité des votes
* Anonymisation des opinions
* Respect du secret du délibéré

Ce module s'intègre avec les modules dossiers, arrêts et base
pour offrir une solution complète de gestion judiciaire.
    """,
    'author': 'Équipe Cour Suprême Sénégal',
    'website': 'https://cour-supreme.sn',
    'license': 'LGPL-3',
    'depends': [
        'cour_supreme_base',
        'cour_supreme_security',
        'cour_supreme_dossiers',
        'calendar',
        'board',
    ],
    'external_dependencies': {
        'python': [
            'cryptography',
            'python-docx',
        ]
    },
    'data': [
        # Sécurité
        'security/security.xml',
        'security/ir.model.access.csv',
        
        # Données de base
        'data/deliberation_types.xml',
        'data/sequences.xml',
        
        # Vues principales
        'views/menu_views.xml',
        'views/deliberation_views.xml',
        'views/seance_views.xml',
        'views/vote_views.xml',
        'views/opinion_views.xml',
        'views/dashboard_deliberations_views.xml',
        
        # Assistants
        'wizards/convocation_wizard.xml',
        'wizards/vote_wizard.xml',
        'wizards/decision_wizard.xml',
        
        # Rapports
        'reports/deliberation_reports.xml',
        'reports/pv_deliberation_reports.xml',
    ],
    'demo': [
        'demo/demo_deliberations.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'cour_supreme_deliberations/static/src/css/deliberations.css',
            'cour_supreme_deliberations/static/src/js/vote_widget.js',
            'cour_supreme_deliberations/static/src/js/deliberation_board.js',
        ],
    },
    'installable': True,
    'auto_install': False,
    'application': True,
    'sequence': 11,
    'post_init_hook': 'post_init_hook',
}