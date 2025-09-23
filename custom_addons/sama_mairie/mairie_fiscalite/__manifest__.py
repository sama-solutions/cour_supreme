# -*- coding: utf-8 -*-
{
    'name': 'SAMA MAIRIE - Fiscalité',
    'version': '18.0.1.0.0',
    'category': 'Administration/Fiscalité',
    'summary': 'Gestion fiscale municipale pour les collectivités locales sénégalaises',
    'description': '''
        Module de gestion fiscale municipale intégré au système SAMA MAIRIE.
        
        Fonctionnalités principales:
        ===========================
        * Gestion des types de taxes municipales
        * Calcul automatique des montants selon la réglementation sénégalaise
        * Gestion des contribuables et de leurs propriétés
        * Émission et suivi des avis d'imposition
        * Gestion des paiements et encaissements
        * Intégration avec le module urbanisme pour les taxes d'urbanisme
        * Tableaux de bord et reporting fiscal
        * Relances automatiques et gestion des impayés
        
        Conformité réglementaire:
        ========================
        * Code général des impôts du Sénégal
        * Code des collectivités locales
        * Procédures fiscales municipales
        * Barèmes officiels des taxes
        
        Interface moderne:
        ==================
        * Vues Kanban pour le suivi visuel
        * Dashboard avec indicateurs clés
        * Graphiques d'analyse et d'évolution
        * Édition en masse et filtres avancés
        
        Intégrations:
        =============
        * Module mairie_citoyen (données des contribuables)
        * Module mairie_urbanisme (taxes d'urbanisme automatiques)
        * Système de notifications (email/SMS)
        * Exports comptables et bancaires
    ''',
    'author': 'SAMA MAIRIE Development Team',
    'website': 'https://github.com/sama-mairie',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'mail',
        'contacts',
        'portal',
        'website',
        'mairie_citoyen',
        'mairie_urbanisme',
    ],
    'data': [
        # Sécurité
        'security/fiscalite_groups.xml',
        'security/ir.model.access.csv',
        
        # Données de base
        'data/fiscalite_sequence.xml',
        'data/fiscalite_types_taxes.xml',
        'data/fiscalite_baremes.xml',
        'data/fiscalite_data.xml',
        'data/mail_templates.xml',
        
        # Vues
        'views/fiscalite_menus.xml',
        'views/fiscalite_type_taxe_views.xml',
        'views/fiscalite_bareme_views.xml',
        'views/fiscalite_contribuable_views.xml',
        'views/fiscalite_propriete_views.xml',
        'views/fiscalite_avis_imposition_views.xml',
        'views/fiscalite_paiement_views.xml',
        'views/fiscalite_relance_views.xml',
        'views/fiscalite_dashboard.xml',
        'views/fiscalite_reports.xml',
        
        # Wizards
        'wizard/fiscalite_emission_avis_views.xml',
        'wizard/fiscalite_calcul_taxes_views.xml',
        'wizard/fiscalite_relance_wizard_views.xml',
        
        # Rapports
        'report/fiscalite_avis_report.xml',
        'report/fiscalite_quittance_report.xml',
        'report/fiscalite_role_report.xml',
    ],
    'demo': [],
    'images': ['static/description/banner.png'],
    'installable': True,
    'auto_install': False,
    'application': True,
    'sequence': 102,
    'external_dependencies': {
        'python': [],
    },
}