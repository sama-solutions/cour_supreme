# -*- coding: utf-8 -*-
{
    'name': 'Cour Suprême du Sénégal - Gestion des Dossiers',
    'version': '18.0.1.0.0',
    'category': 'Justice/Dossiers',
    'summary': 'Module de gestion des dossiers judiciaires pour la Cour Suprême du Sénégal',
    'description': """
Module de Gestion des Dossiers - Cour Suprême du Sénégal
========================================================

Ce module implémente la gestion complète des dossiers judiciaires pour la
Cour Suprême du Sénégal, couvrant toutes les chambres et types de procédures.

Fonctionnalités principales :
-----------------------------
* Gestion complète du cycle de vie des dossiers
* Suivi des parties (demandeurs, défendeurs, intervenants)
* Gestion des pièces et documents
* Workflow de traitement par chambre
* Assignation aux formations de jugement
* Suivi des délais légaux et procéduraux
* Historique complet des actions
* Notifications automatiques
* Rapports et statistiques

Types de dossiers supportés :
----------------------------
* Pourvois en cassation (civil, pénal, administratif)
* Recours constitutionnels
* Contentieux électoral
* Conflits de compétence
* Demandes d'avis
* Procédures d'urgence

Workflow judiciaire :
--------------------
* Enregistrement et numérotation automatique
* Vérification de recevabilité
* Assignation à la formation compétente
* Instruction et mise en état
* Fixation en délibéré
* Prononcé de la décision
* Notification aux parties

Conformité légale :
------------------
* Respect du Code de procédure civile sénégalais
* Conformité aux délais légaux
* Traçabilité complète des actions
* Respect de la confidentialité
* Archivage légal des dossiers

Ce module s'intègre parfaitement avec les modules de base, sécurité,
délibérations et arrêts pour offrir une solution complète.
    """,
    'author': 'Équipe Cour Suprême Sénégal',
    'website': 'https://cour-supreme.sn',
    'license': 'LGPL-3',
    'depends': [
        'cour_supreme_base',
        'cour_supreme_security',
        'mail',
        'document',
        'web_timeline',
    ],
    'external_dependencies': {
        'python': [
            'python-docx',
            'pypdf2',
            'pillow',
        ]
    },
    'data': [
        # Sécurité
        'security/security.xml',
        'security/ir.model.access.csv',
        
        # Données de base
        'data/dossier_types.xml',
        'data/statuts_data.xml',
        'data/sequences.xml',
        
        # Vues principales
        'views/menu_views.xml',
        'views/dossier_views.xml',
        'views/partie_views.xml',
        'views/piece_views.xml',
        'views/action_views.xml',
        'views/dashboard_dossiers_views.xml',
        
        # Assistants
        'wizards/dossier_assignment_wizard.xml',
        'wizards/dossier_transfer_wizard.xml',
        'wizards/notification_wizard.xml',
        
        # Rapports
        'reports/dossier_reports.xml',
        'reports/statistiques_reports.xml',
    ],
    'demo': [
        'demo/demo_dossiers.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'cour_supreme_dossiers/static/src/css/dossiers.css',
            'cour_supreme_dossiers/static/src/js/dossier_timeline.js',
            'cour_supreme_dossiers/static/src/js/dossier_dashboard.js',
        ],
    },
    'installable': True,
    'auto_install': False,
    'application': True,
    'sequence': 10,
    'post_init_hook': 'post_init_hook',
}