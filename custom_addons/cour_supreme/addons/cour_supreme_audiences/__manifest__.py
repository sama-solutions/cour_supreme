# -*- coding: utf-8 -*-
{
    'name': 'Cour Suprême du Sénégal - Audiences et Calendrier',
    'version': '18.0.1.0.0',
    'category': 'Justice/Audiences',
    'summary': 'Module de gestion des audiences et du calendrier judiciaire pour la Cour Suprême du Sénégal',
    'description': """
Module de Gestion des Audiences et Calendrier - Cour Suprême du Sénégal
========================================================================

Ce module implémente la gestion complète des audiences et du calendrier
judiciaire de la Cour Suprême du Sénégal, optimisant la planification
et l'organisation des séances de jugement.

Fonctionnalités principales :
-----------------------------
* Planification intelligente des audiences
* Calendrier judiciaire unifié toutes chambres
* Optimisation automatique des créneaux
* Gestion des salles d'audience
* Convocations automatiques multi-canaux
* Procès-verbaux d'audience automatisés
* Suivi des présences et absences
* Gestion des reports et renvois
* Statistiques de fréquentation

Types d'audiences supportés :
----------------------------
* Audiences de plaidoiries
* Audiences de mise en état
* Audiences de référé
* Audiences constitutionnelles
* Audiences électorales
* Audiences de délibéré public
* Audiences solennelles

Planification intelligente :
---------------------------
* Algorithme d'optimisation des créneaux
* Respect des contraintes de disponibilité
* Évitement des conflits d'agenda
* Priorisation selon l'urgence
* Équilibrage de la charge par formation
* Respect des délais légaux
* Optimisation des déplacements

Gestion des salles :
-------------------
* Réservation automatique des salles
* Gestion des équipements spécialisés
* Capacité et configuration adaptées
* Maintenance et disponibilité
* Sécurité et contrôle d'accès
* Enregistrement audio/vidéo

Convocations automatiques :
--------------------------
* Notifications multi-canaux (email, SMS, courrier)
* Personnalisation par type de partie
* Rappels automatiques programmés
* Confirmation de réception
* Gestion des accusés de réception
* Traçabilité complète des envois

Procès-verbaux automatisés :
---------------------------
* Génération automatique depuis templates
* Capture des éléments essentiels
* Signature électronique intégrée
* Archivage automatique
* Recherche et indexation
* Export multi-formats

Gestion des présences :
----------------------
* Pointage électronique des participants
* Suivi des retards et absences
* Gestion des excuses et empêchements
* Statistiques de ponctualité
* Alertes en temps réel
* Rapports de fréquentation

Intégrations :
-------------
* Synchronisation avec module Dossiers
* Liaison avec Délibérations
* Intégration avec Arrêts
* Connexion calendriers externes
* API pour applications mobiles
* Interfaces avec systèmes tiers

Ce module complète parfaitement l'écosystème judiciaire
numérique pour une gestion optimale des audiences.
    """,
    'author': 'Équipe Cour Suprême Sénégal',
    'website': 'https://cour-supreme.sn',
    'license': 'LGPL-3',
    'depends': [
        'cour_supreme_base',
        'cour_supreme_security',
        'cour_supreme_dossiers',
        'cour_supreme_deliberations',
        'cour_supreme_arrets',
        'calendar',
        'resource',
        'hr_holidays',
        'mail',
        'sms',
    ],
    'external_dependencies': {
        'python': [
            'icalendar',
            'python-dateutil',
            'pytz',
            'reportlab',
        ]
    },
    'data': [
        # Sécurité
        'security/security.xml',
        'security/ir.model.access.csv',
        
        # Données de base
        'data/audience_types.xml',
        'data/salles_audience.xml',
        'data/sequences.xml',
        'data/calendrier_config.xml',
        'data/notification_templates.xml',
        
        # Vues principales
        'views/menu_views.xml',
        'views/audience_views.xml',
        'views/calendrier_views.xml',
        'views/salle_audience_views.xml',
        'views/convocation_views.xml',
        'views/pv_audience_views.xml',
        'views/dashboard_audiences_views.xml',
        
        # Assistants
        'wizards/audience_planification_wizard.xml',
        'wizards/convocation_wizard.xml',
        'wizards/report_audience_wizard.xml',
        'wizards/optimisation_calendrier_wizard.xml',
        
        # Rapports
        'reports/audience_reports.xml',
        'reports/calendrier_reports.xml',
        'reports/statistiques_reports.xml',
        'reports/pv_audience_reports.xml',
        
        # Vues calendrier
        'views/calendar_audience_views.xml',
        'views/resource_calendar_views.xml',
    ],
    'demo': [
        'demo/demo_audiences.xml',
        'demo/demo_salles.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'cour_supreme_audiences/static/src/css/audiences.css',
            'cour_supreme_audiences/static/src/css/calendrier.css',
            'cour_supreme_audiences/static/src/js/audience_calendar.js',
            'cour_supreme_audiences/static/src/js/planification_widget.js',
            'cour_supreme_audiences/static/src/js/salle_booking.js',
        ],
        'web.assets_frontend': [
            'cour_supreme_audiences/static/src/css/portal_audiences.css',
            'cour_supreme_audiences/static/src/js/audience_public.js',
        ],
    },
    'installable': True,
    'auto_install': False,
    'application': True,
    'sequence': 13,
    'post_init_hook': 'post_init_hook',
}