# Contexte Claude Code - SAMA MAIRIE

## Projet Actuel
**Développement de 17 micro-modules de gestion municipale pour le Sénégal**

## Environnement Technique
- **Plateforme**: Odoo 18 Community Edition
- **Langage**: Python 3.11+
- **Base de données**: PostgreSQL 13+
- **Framework Frontend**: Owl.js
- **Port de test**: 8084

## Contraintes Strictes Odoo 18 CE

### ✅ Dépendances Autorisées
- `base`, `mail`, `contacts`, `portal` (socle sûr)
- `website`, `sale_management`, `purchase`, `stock` (fonctionnels CE)

### ❌ Modules Interdits
- `account` (comptabilité Enterprise)
- `social_media` (obsolète)
- `website_mail`, `website_sms` (non garantis CE)
- `website_payment` (configuration utilisateur)
- `account_consolidation` (retiré)

## Modules SAMA MAIRIE

### ✅ Existants (3)
1. `mairie_citoyen` - Socle de base
2. `mairie_citoyen_public` - Interface publique
3. `mairie_etat_civil` - État civil

### 🎯 En Cours
4. `mairie_urbanisme` - **PRIORITÉ 1**

### 🔄 À Développer (13)
5. `mairie_environnement`
6. `mairie_sante_social`
7. `mairie_education_culture`
8. `mairie_dev_eco`
9. `mairie_domaine_forets`
10. `mairie_protection_civile`
11. `mairie_assainissement`
12. `mairie_equipements`
13. `mairie_fiscalite`
14. `mairie_police`
15. `mairie_police_plainte`
16. `mairie_services_citoyens`
17. `mairie_gestion_interne`
18. `mairie_contrats`

## Standards UI Obligatoires
- ✅ **KANBAN** sur toutes les vues principales
- ✅ **DASHBOARD** avec métriques
- ✅ **CHARTS** pour l'analyse de données
- ✅ Vues liste avec `multi_edit="1"`
- ✅ En-têtes fixes (`sticky headers`)

## Réglementation Sénégalaise
- Code de l'urbanisme du Sénégal
- Code général des collectivités locales
- Décrets d'application spécifiques
- Bonnes pratiques administratives

## Workflow Spec-Driven
1. `/constitution` - Principes du projet
2. `/specify` - Spécifications fonctionnelles
3. `/clarify` - Résolution des ambiguïtés
4. `/plan` - Plan technique détaillé
5. `/tasks` - Décomposition en tâches
6. `/implement` - Développement guidé

## Outils Disponibles
- `module_test_manager.sh` - Tests automatisés
- Spécifications détaillées dans le répertoire
- Constitution du projet établie
- Templates Odoo optimisés

## Objectif Immédiat
**Développer le module `mairie_urbanisme`** comme pilote pour valider la méthodologie avant passage à l'échelle sur les 13 modules restants.

## Localisation
- **Répertoire de travail**: `/home/grand-as/psagsn/custom_addons/sama_mairie/spec_development/`
- **Modules cibles**: `/home/grand-as/psagsn/custom_addons/sama_mairie/`
- **Tests**: Port 8084 avec bases dédiées

---

*Contexte mis à jour pour le développement efficace avec Claude Code*