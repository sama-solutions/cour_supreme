# Guide de Démarrage Rapide - Module Odoo 18 CE pour la Cour Suprême du Sénégal

## Vue d'ensemble

Ce guide vous permettra de démarrer rapidement avec le développement du module Odoo 18 CE pour la Cour Suprême du Sénégal en utilisant la méthodologie Specify (Spec-Driven Development).

## Prérequis

### Outils Requis
- **Python 3.11+** avec pip et venv
- **PostgreSQL 15+** 
- **Git** pour le contrôle de version
- **Node.js 18+** pour les outils frontend
- **Docker** (optionnel, pour l'environnement conteneurisé)
- **VS Code** ou IDE similaire avec extensions Python et Odoo

### Connaissances Recommandées
- Développement Python et framework Odoo
- Bases de données PostgreSQL
- Développement web (HTML, CSS, JavaScript)
- Méthodologie Agile et Spec-Driven Development

## Installation Rapide

### 1. Configuration de l'Environnement

#### Option A : Installation Native

```bash
# 1. Cloner le repository
git clone https://github.com/votre-org/cour-supreme-senegal.git
cd cour-supreme-senegal

# 2. Créer l'environnement virtuel Python
python3.11 -m venv venv
source venv/bin/activate  # Linux/Mac
# ou
venv\Scripts\activate     # Windows

# 3. Installer les dépendances
pip install -r requirements.txt

# 4. Configurer PostgreSQL
sudo -u postgres createuser -d odoo
sudo -u postgres createdb -O odoo cour_supreme_dev

# 5. Configurer Odoo
cp config/odoo.conf.example config/odoo.conf
# Éditer config/odoo.conf avec vos paramètres
```

#### Option B : Installation avec Docker

```bash
# 1. Cloner le repository
git clone https://github.com/votre-org/cour-supreme-senegal.git
cd cour-supreme-senegal

# 2. Démarrer avec Docker Compose
docker-compose up -d

# 3. Vérifier que les services sont actifs
docker-compose ps
```

### 2. Configuration Initiale

```bash
# 1. Initialiser la base de données
./odoo-bin -c config/odoo.conf -d cour_supreme_dev -i base --stop-after-init

# 2. Installer les modules de base
./odoo-bin -c config/odoo.conf -d cour_supreme_dev -i cour_supreme_base --stop-after-init

# 3. Démarrer le serveur de développement
./odoo-bin -c config/odoo.conf -d cour_supreme_dev --dev=all
```

### 3. Vérification de l'Installation

1. Ouvrir http://localhost:8069 dans votre navigateur
2. Se connecter avec admin/admin
3. Vérifier que le module "Cour Suprême - Base" est installé
4. Accéder au menu "Cour Suprême" dans l'interface

## Structure du Projet

```
cour-supreme-senegal/
├── .specify/                    # Configuration Specify
│   ├── memory/
│   │   └── constitution.md      # Constitution du projet
│   ├── scripts/                 # Scripts d'automatisation
│   └── templates/               # Templates Specify
├── specs/                       # Spécifications du projet
│   └── 001-cour-supreme-senegal/
│       ├── spec.md              # Spécification principale
│       ├── plan.md              # Plan technique
│       ├── tasks.md             # Plan de tâches
│       ├── research.md          # Recherche et analyse
│       ├── data-model.md        # Modèle de données
│       └── quickstart.md        # Ce guide
├── addons/                      # Modules Odoo
│   ├── cour_supreme_base/       # Module principal
│   ├── cour_supreme_dossiers/   # Gestion des dossiers
│   ├── cour_supreme_deliberations/ # Délibérations
│   ├── cour_supreme_arrets/     # Gestion des arrêts
│   ├── cour_supreme_transparency/ # Transparence
│   ├── cour_supreme_reporting/  # Reporting
│   ├── cour_supreme_security/   # Sécurité
│   └── cour_supreme_integration/ # Intégrations
├── config/                      # Configuration
│   ├── odoo.conf               # Configuration Odoo
│   └── nginx.conf              # Configuration Nginx
├── tests/                       # Tests automatisés
├── docs/                        # Documentation
├── docker-compose.yml           # Configuration Docker
├── requirements.txt             # Dépendances Python
└── README.md                    # Documentation principale
```

## Développement avec Specify

### Utilisation des Commandes Slash

Le projet utilise la méthodologie Specify avec des commandes slash pour structurer le développement :

#### `/constitution` - Établir les Principes
```
/constitution Créer les principes de développement pour un système judiciaire sécurisé, 
transparent et efficace, en respectant les standards légaux sénégalais et les bonnes 
pratiques de développement logiciel.
```

#### `/specify` - Définir les Spécifications
```
/specify Développer un module Odoo 18 CE complet pour la Cour Suprême du Sénégal qui 
digitalise l'ensemble des processus judiciaires, de l'enregistrement des pourvois 
jusqu'à la publication des arrêts, en garantissant la transparence et l'efficacité.
```

#### `/clarify` - Clarifier les Exigences
```
/clarify Préciser les aspects techniques, légaux et organisationnels du système, 
notamment les workflows judiciaires spécifiques, les exigences de sécurité et 
les contraintes de performance.
```

#### `/plan` - Créer le Plan Technique
```
/plan Utiliser Odoo 18 CE avec PostgreSQL, développer une architecture modulaire 
sécurisée, implémenter les workflows judiciaires avec interface web responsive 
et API REST pour intégrations futures.
```

#### `/tasks` - Générer les Tâches
```
/tasks Créer un plan de tâches détaillé en 4 phases sur 40 semaines avec sprints 
de 2 semaines, équipe de 8 développeurs, tests continus et déploiement progressif.
```

#### `/implement` - Exécuter l'Implémentation
```
/implement Développer les modules selon le plan de tâches, en commençant par 
l'infrastructure de base, puis les fonctionnalités métier, et enfin les 
fonctionnalités avancées.
```

## Premiers Pas de Développement

### 1. Créer un Nouveau Module

```bash
# Générer la structure d'un nouveau module
./scripts/create_module.sh cour_supreme_nouveau_module

# Structure générée :
addons/cour_supreme_nouveau_module/
├── __init__.py
├── __manifest__.py
├── models/
│   ├── __init__.py
│   └── nouveau_model.py
├── views/
│   └── nouveau_views.xml
├── security/
│   ├── ir.model.access.csv
│   └── security.xml
├── data/
└── static/
    ├── description/
    │   └── icon.png
    ├── src/
    │   ├── css/
    │   └── js/
    └── lib/
```

### 2. Développer un Modèle Simple

```python
# addons/cour_supreme_base/models/exemple.py
from odoo import models, fields, api

class ExempleModel(models.Model):
    _name = 'cour.supreme.exemple'
    _description = 'Modèle d\'exemple'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    
    name = fields.Char('Nom', required=True, tracking=True)
    description = fields.Text('Description')
    active = fields.Boolean('Actif', default=True)
    
    @api.model
    def create(self, vals):
        # Logique métier lors de la création
        return super().create(vals)
```

### 3. Créer une Vue

```xml
<!-- addons/cour_supreme_base/views/exemple_views.xml -->
<?xml version="1.0" encoding="utf-8"?>
<odoo>
    <record id="view_exemple_tree" model="ir.ui.view">
        <field name="name">cour.supreme.exemple.tree</field>
        <field name="model">cour.supreme.exemple</field>
        <field name="arch" type="xml">
            <tree>
                <field name="name"/>
                <field name="description"/>
                <field name="active"/>
            </tree>
        </field>
    </record>
    
    <record id="view_exemple_form" model="ir.ui.view">
        <field name="name">cour.supreme.exemple.form</field>
        <field name="model">cour.supreme.exemple</field>
        <field name="arch" type="xml">
            <form>
                <sheet>
                    <group>
                        <field name="name"/>
                        <field name="description"/>
                        <field name="active"/>
                    </group>
                </sheet>
                <div class="oe_chatter">
                    <field name="message_follower_ids"/>
                    <field name="activity_ids"/>
                    <field name="message_ids"/>
                </div>
            </form>
        </field>
    </record>
    
    <record id="action_exemple" model="ir.actions.act_window">
        <field name="name">Exemples</field>
        <field name="res_model">cour.supreme.exemple</field>
        <field name="view_mode">tree,form</field>
    </record>
    
    <menuitem id="menu_exemple" 
              name="Exemples" 
              parent="cour_supreme_base.menu_cour_supreme_root"
              action="action_exemple"/>
</odoo>
```

### 4. Configurer la Sécurité

```csv
# addons/cour_supreme_base/security/ir.model.access.csv
id,name,model_id:id,group_id:id,perm_read,perm_write,perm_create,perm_unlink
access_exemple_user,cour.supreme.exemple.user,model_cour_supreme_exemple,group_cour_supreme_user,1,1,1,0
access_exemple_manager,cour.supreme.exemple.manager,model_cour_supreme_exemple,group_cour_supreme_manager,1,1,1,1
```

### 5. Écrire des Tests

```python
# addons/cour_supreme_base/tests/test_exemple.py
from odoo.tests.common import TransactionCase

class TestExemple(TransactionCase):
    
    def setUp(self):
        super().setUp()
        self.Exemple = self.env['cour.supreme.exemple']
    
    def test_create_exemple(self):
        """Test de création d'un exemple"""
        exemple = self.Exemple.create({
            'name': 'Test Exemple',
            'description': 'Description de test'
        })
        self.assertEqual(exemple.name, 'Test Exemple')
        self.assertTrue(exemple.active)
    
    def test_exemple_required_fields(self):
        """Test des champs obligatoires"""
        with self.assertRaises(Exception):
            self.Exemple.create({
                'description': 'Sans nom'
            })
```

## Workflows de Développement

### 1. Cycle de Développement

```bash
# 1. Créer une branche pour la fonctionnalité
git checkout -b feature/nouvelle-fonctionnalite

# 2. Développer la fonctionnalité
# - Modifier les modèles
# - Créer/modifier les vues
# - Ajouter les tests
# - Mettre à jour la documentation

# 3. Tester localement
python -m pytest addons/cour_supreme_base/tests/

# 4. Mettre à jour le module
./odoo-bin -c config/odoo.conf -d cour_supreme_dev -u cour_supreme_base --stop-after-init

# 5. Tester manuellement
./odoo-bin -c config/odoo.conf -d cour_supreme_dev

# 6. Commiter et pousser
git add .
git commit -m "feat: ajouter nouvelle fonctionnalité"
git push origin feature/nouvelle-fonctionnalite

# 7. Créer une Pull Request
```

### 2. Tests et Qualité

```bash
# Tests unitaires
python -m pytest addons/ -v

# Tests de couverture
python -m pytest addons/ --cov=addons --cov-report=html

# Linting Python
flake8 addons/
pylint addons/

# Tests de sécurité
bandit -r addons/

# Tests de performance
python -m pytest addons/ --benchmark-only
```

### 3. Déploiement

```bash
# Déploiement sur staging
ansible-playbook -i inventory/staging deploy.yml

# Tests d'intégration sur staging
python -m pytest tests/integration/ --env=staging

# Déploiement en production (après validation)
ansible-playbook -i inventory/production deploy.yml
```

## Outils de Développement

### 1. Extensions VS Code Recommandées

```json
{
    "recommendations": [
        "ms-python.python",
        "ms-python.flake8",
        "ms-python.pylint",
        "jigar-patel.odoosnippets",
        "ms-vscode.vscode-json",
        "redhat.vscode-xml",
        "ms-vscode.vscode-css",
        "bradlc.vscode-tailwindcss"
    ]
}
```

### 2. Configuration de Débogage

```json
// .vscode/launch.json
{
    "version": "0.2.0",
    "configurations": [
        {
            "name": "Odoo Debug",
            "type": "python",
            "request": "launch",
            "program": "${workspaceFolder}/odoo-bin",
            "args": [
                "-c", "config/odoo.conf",
                "-d", "cour_supreme_dev",
                "--dev=all"
            ],
            "console": "integratedTerminal",
            "cwd": "${workspaceFolder}"
        }
    ]
}
```

### 3. Scripts Utiles

```bash
# scripts/reset_db.sh - Réinitialiser la base de données
#!/bin/bash
dropdb cour_supreme_dev
createdb -O odoo cour_supreme_dev
./odoo-bin -c config/odoo.conf -d cour_supreme_dev -i base --stop-after-init

# scripts/update_modules.sh - Mettre à jour tous les modules
#!/bin/bash
./odoo-bin -c config/odoo.conf -d cour_supreme_dev -u all --stop-after-init

# scripts/run_tests.sh - Exécuter tous les tests
#!/bin/bash
python -m pytest addons/ -v --cov=addons --cov-report=html
```

## Bonnes Pratiques

### 1. Convention de Nommage

```python
# Modèles : PascalCase avec préfixe
class CourSupremeDossier(models.Model):
    _name = 'cour.supreme.dossier'

# Champs : snake_case
numero_dossier = fields.Char('Numéro de dossier')

# Méthodes : snake_case avec préfixe action_ pour les boutons
def action_valider_dossier(self):
    pass

# Vues : snake_case avec préfixe view_
view_dossier_form = "view_dossier_form"
```

### 2. Structure des Commits

```
type(scope): description courte

Description plus détaillée si nécessaire

Types:
- feat: nouvelle fonctionnalité
- fix: correction de bug
- docs: documentation
- style: formatage, pas de changement de code
- refactor: refactoring
- test: ajout/modification de tests
- chore: maintenance

Exemples:
feat(dossiers): ajouter enregistrement automatique des pourvois
fix(arrets): corriger génération PDF des arrêts
docs(api): mettre à jour documentation API REST
```

### 3. Sécurité

```python
# Toujours valider les données d'entrée
@api.constrains('numero_dossier')
def _check_numero_dossier(self):
    for record in self:
        if not re.match(r'^CS-\d{4}-\d{4}$', record.numero_dossier):
            raise ValidationError("Format de numéro invalide")

# Utiliser les groupes de sécurité
@api.model
def create(self, vals):
    if not self.env.user.has_group('cour_supreme_base.group_greffier'):
        raise AccessError("Accès refusé")
    return super().create(vals)

# Chiffrer les données sensibles
contenu_confidentiel = fields.Text('Contenu', encrypt=True)
```

## Ressources et Support

### Documentation
- [Documentation Odoo 18](https://www.odoo.com/documentation/18.0/)
- [Guide Specify](https://github.com/github/spec-kit)
- [Documentation du projet](./docs/)

### Communauté
- [Forum Odoo](https://www.odoo.com/forum/)
- [GitHub Issues](https://github.com/votre-org/cour-supreme-senegal/issues)
- [Slack de l'équipe](#)

### Support
- **Email** : support@cour-supreme-senegal.sn
- **Téléphone** : +221 XX XXX XX XX
- **Heures** : Lundi-Vendredi 8h-18h GMT

## Prochaines Étapes

1. **Familiarisation** : Explorer le code existant et la documentation
2. **Environnement** : Configurer votre environnement de développement
3. **Premier module** : Créer un module simple pour vous familiariser
4. **Contribution** : Choisir une tâche dans le backlog et contribuer
5. **Formation** : Participer aux sessions de formation de l'équipe

Ce guide de démarrage rapide vous donne les bases pour commencer à contribuer efficacement au projet. N'hésitez pas à consulter la documentation complète et à demander de l'aide à l'équipe !