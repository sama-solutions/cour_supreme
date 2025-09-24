# -*- coding: utf-8 -*-
{
    'name': 'Cour Suprême du Sénégal - Base',
    'version': '18.0.1.0.0',
    'category': 'Justice/Legal',
    'summary': 'Module de base pour la gestion de la Cour Suprême du Sénégal',
    'description': """
Module de Base - Cour Suprême du Sénégal
=========================================

Ce module constitue la fondation du système de gestion de la Cour Suprême du Sénégal.
Il fournit les fonctionnalités de base nécessaires à tous les autres modules :

Fonctionnalités principales :
-----------------------------
* Configuration générale du système
* Gestion des utilisateurs et rôles spécialisés
* Modèles de données de base (formations, spécialités)
* Sécurité et contrôle d'accès
* Audit trail et logging
* Interface utilisateur de base

Rôles utilisateurs :
-------------------
* Premier Président
* Président de Chambre
* Conseiller
* Greffier en Chef
* Greffier
* Administrateur Système

Sécurité :
----------
* Authentification renforcée
* Contrôle d'accès granulaire
* Audit trail complet
* Chiffrement des données sensibles

Ce module est requis pour tous les autres modules du système Cour Suprême.
    """,
    'author': 'Équipe Cour Suprême Sénégal',
    'website': 'https://cour-supreme.sn',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'web',
        'mail',
        'auth_ldap',
        'document',
        'hr',
    ],
    'data': [
        # Sécurité
        'security/security.xml',
        'security/ir.model.access.csv',
        
        # Données de base
        'data/specialites_data.xml',
        'data/formations_data.xml',
        'data/config_data.xml',
        
        # Vues
        'views/menu_views.xml',
        'views/config_views.xml',
        'views/formation_views.xml',
        'views/specialite_views.xml',
        'views/user_views.xml',
        'views/audit_log_views.xml',
        'views/dashboard_views.xml',
    ],
    'demo': [
        'demo/demo_data.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'cour_supreme_base/static/src/css/cour_supreme.css',
            'cour_supreme_base/static/src/js/dashboard.js',
        ],
        'web.assets_frontend': [
            'cour_supreme_base/static/src/css/frontend.css',
        ],
    },
    'images': ['static/description/banner.png'],
    'installable': True,
    'auto_install': False,
    'application': True,
    'sequence': 1,
    'pre_init_hook': 'pre_init_hook',
    'post_init_hook': 'post_init_hook',
    'uninstall_hook': 'uninstall_hook',
}