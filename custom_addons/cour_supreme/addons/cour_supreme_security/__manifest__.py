# -*- coding: utf-8 -*-
{
    'name': 'Cour Suprême du Sénégal - Sécurité Avancée',
    'version': '18.0.1.0.0',
    'category': 'Justice/Security',
    'summary': 'Module de sécurité avancée pour la Cour Suprême du Sénégal',
    'description': """
Module de Sécurité Avancée - Cour Suprême du Sénégal
====================================================

Ce module implémente les fonctionnalités de sécurité avancées pour le système
de gestion de la Cour Suprême du Sénégal.

Fonctionnalités principales :
-----------------------------
* Chiffrement AES-256 des données sensibles
* Authentification multi-facteurs (MFA)
* Gestion avancée des sessions
* Politique de mots de passe renforcée
* Surveillance de sécurité en temps réel
* API REST sécurisée
* Audit de sécurité avancé
* Protection contre les attaques

Sécurité implémentée :
---------------------
* Chiffrement symétrique et asymétrique
* Tokens JWT pour API
* Rate limiting et protection DDoS
* Détection d'intrusion
* Sauvegarde chiffrée
* Conformité RGPD

Performance :
------------
* Cache Redis optimisé
* Index de base de données
* Compression des données
* Optimisation des requêtes

Ce module nécessite le module cour_supreme_base et des bibliothèques
de chiffrement supplémentaires.
    """,
    'author': 'Équipe Cour Suprême Sénégal',
    'website': 'https://cour-supreme.sn',
    'license': 'LGPL-3',
    'depends': [
        'cour_supreme_base',
        'auth_totp',  # Pour MFA
        'web_session_timeout',  # Gestion sessions
    ],
    'external_dependencies': {
        'python': [
            'cryptography',
            'pyotp',
            'qrcode',
            'jwt',
            'bcrypt',
            'redis',
        ]
    },
    'data': [
        # Sécurité
        'security/security.xml',
        'security/ir.model.access.csv',
        
        # Vues
        'views/security_views.xml',
        'views/mfa_views.xml',
        'views/session_views.xml',
        'views/api_views.xml',
        
        # Données
        'data/security_config.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'cour_supreme_security/static/src/css/security.css',
            'cour_supreme_security/static/src/js/mfa.js',
            'cour_supreme_security/static/src/js/security_dashboard.js',
        ],
    },
    'installable': True,
    'auto_install': False,
    'application': False,
    'sequence': 2,
    'post_init_hook': 'post_init_hook',
}