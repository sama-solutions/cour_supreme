# -*- coding: utf-8 -*-
{
    'name': 'Mairie État Civil',
    'version': '1.0.0',
    'category': 'Municipal Management',
    'summary': 'Gestion de l\'état civil et de la population',
    'description': """
Mairie État Civil - Gestion des Actes d'État Civil
=================================================

Ce micromodule gère les actes d'état civil et la population :

Fonctionnalités principales :
* Gestion des naissances
* Gestion des mariages  
* Gestion des décès
* Génération de certificats
* Légalisations
* Registres d'état civil

Intégration avec mairie_citoyen pour les données citoyens.
    """,
    'author': 'SAMA Transparent State Solutions - Solutions Transparentes pour État, Mamadou Mbagnick DOGUE, Rassol DOGUE',
    'website': 'https://mairie-citoyen.sn',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'mail',
        'mairie_citoyen',
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/etat_civil_views.xml',
        'views/menu_views.xml',
    ],
    'demo': [
        'data/demo_data.xml'
    ],
    'installable': True,
    'auto_install': False,
    'application': False,
    'sequence': 20,
}# -*- coding: utf-8 -*-
{
    'name': 'Mairie État Civil',
    'version': '1.0.0',
    'category': 'Municipal Management',
    'summary': 'Gestion de l\'état civil et de la population',
    'description': """
Mairie État Civil - Gestion des Actes d'État Civil
=================================================

Ce micromodule gère les actes d'état civil et la population :

Fonctionnalités principales :
* Gestion des naissances
* Gestion des mariages  
* Gestion des décès
* Génération de certificats
* Légalisations
* Registres d'état civil

Intégration avec mairie_citoyen pour les données citoyens.
    """,
    'author': 'SAMA Transparent State Solutions - Solutions Transparentes pour État, Mamadou Mbagnick DOGUE, Rassol DOGUE',
    'website': 'https://mairie-citoyen.sn',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'mail',
        'mairie_citoyen',
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/etat_civil_views.xml',
        'views/menu_views.xml',
    ],
    'demo': [
        'data/demo_data.xml'
    ],
    'installable': True,
    'auto_install': False,
    'application': False,
    'sequence': 20,
}