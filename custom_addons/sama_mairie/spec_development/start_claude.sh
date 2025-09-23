#!/bin/bash

# Script de démarrage pour Claude Code - SAMA MAIRIE
# Prépare l'environnement et lance Claude Code avec le bon contexte

set -e

# Configuration
PROJECT_DIR="/home/grand-as/psagsn/custom_addons/sama_mairie/spec_development"
CLAUDE_DIR="$PROJECT_DIR/.claude"

# Couleurs pour l'affichage
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${BLUE}🚀 Démarrage de l'environnement SAMA MAIRIE${NC}"
echo -e "${BLUE}================================================${NC}"

# Vérifier que nous sommes dans le bon répertoire
if [ ! -d "$CLAUDE_DIR" ]; then
    echo -e "${YELLOW}⚠️  Répertoire Claude non trouvé. Initialisation...${NC}"
    cd "$PROJECT_DIR"
    specify init --here --ai claude --force
fi

# Aller dans le répertoire du projet
cd "$PROJECT_DIR"

echo -e "${GREEN}📁 Répertoire de travail:${NC} $PROJECT_DIR"
echo -e "${GREEN}🎯 Objectif:${NC} Développement module mairie_urbanisme"
echo -e "${GREEN}🛠️  Outils disponibles:${NC}"
echo "   - Commandes Spec Kit: /constitution, /specify, /clarify, /plan, /tasks, /implement"
echo "   - Script de test: ./module_test_manager.sh"
echo "   - Documentation complète dans le répertoire"

echo ""
echo -e "${BLUE}📋 Prochaines étapes recommandées:${NC}"
echo "1. Utiliser /constitution pour réviser les principes"
echo "2. Utiliser /specify pour le module mairie_urbanisme"
echo "3. Suivre le workflow Spec-Driven complet"

echo ""
echo -e "${GREEN}✅ Environnement prêt pour Claude Code${NC}"
echo -e "${YELLOW}💡 Consultez CLAUDE_QUICKSTART.md pour démarrer rapidement${NC}"

# Afficher le statut des modules
echo ""
echo -e "${BLUE}📊 État des modules SAMA MAIRIE:${NC}"
./module_test_manager.sh list

echo ""
echo -e "${GREEN}🎬 Vous pouvez maintenant utiliser les commandes Spec Kit!${NC}"