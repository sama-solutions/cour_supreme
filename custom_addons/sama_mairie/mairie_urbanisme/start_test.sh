#!/bin/bash

# Script de test pour le module mairie_urbanisme
# Utilise le gestionnaire de tests centralisé

set -e

# Configuration
MODULE_NAME="mairie_urbanisme"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SPEC_DIR="$(dirname "$(dirname "$SCRIPT_DIR")")/spec_development"

# Couleurs pour l'affichage
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${BLUE}🧪 Test du module $MODULE_NAME${NC}"
echo -e "${BLUE}================================${NC}"

# Vérifier que le gestionnaire de tests existe
if [ ! -f "$SPEC_DIR/module_test_manager.sh" ]; then
    echo -e "${YELLOW}⚠️  Gestionnaire de tests non trouvé. Utilisation du script local.${NC}"
    
    # Configuration locale
    ODOO_PORT=8084
    ODOO_PATH="/var/odoo/odoo18"
    VENV_PATH="/home/grand-as/psagsn/odoo18-venv"
    ADDONS_PATH="/home/grand-as/psagsn/custom_addons"
    DB_NAME="test_${MODULE_NAME}"
    export PGUSER=odoo
    export PGPASSWORD=odoo
    
    echo -e "${BLUE}📋 Configuration:${NC}"
    echo "  Module: $MODULE_NAME"
    echo "  Port: $ODOO_PORT"
    echo "  Base de données: $DB_NAME"
    echo "  Addons: $ADDONS_PATH"
    
    # Arrêter les processus existants sur le port
    echo -e "${BLUE}🛑 Arrêt des processus sur le port $ODOO_PORT...${NC}"
    pkill -f "port $ODOO_PORT" || true
    sleep 2
    
    # Créer la base de données de test
    echo -e "${BLUE}🗄️  Création de la base de données $DB_NAME...${NC}"
    dropdb --if-exists $DB_NAME 2>/dev/null || true
    createdb $DB_NAME
    
    # Installer le module
    echo -e "${BLUE}📦 Installation du module $MODULE_NAME...${NC}"
    cd $ODOO_PATH
    source $VENV_PATH/bin/activate
    python3 odoo-bin \
        --addons-path=$ADDONS_PATH \
        --database=$DB_NAME \
        --init=$MODULE_NAME \
        --stop-after-init \
        --log-level=info
    
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✅ Module installé avec succès${NC}"
        
        # Démarrer Odoo en mode test
        echo -e "${BLUE}🚀 Démarrage d'Odoo en mode test...${NC}"
        source $VENV_PATH/bin/activate
        python3 odoo-bin \
            --addons-path=$ADDONS_PATH \
            --database=$DB_NAME \
            --http-port=$ODOO_PORT &
        
        echo -e "${GREEN}✅ Odoo démarré sur http://localhost:$ODOO_PORT${NC}"
        echo -e "${YELLOW}💡 Appuyez sur Ctrl+C pour arrêter le test${NC}"
        
        # Attendre l'interruption
        wait
    else
        echo -e "${RED}❌ Erreur lors de l'installation du module${NC}"
        exit 1
    fi
    
else
    # Utiliser le gestionnaire centralisé
    echo -e "${BLUE}🔧 Utilisation du gestionnaire de tests centralisé${NC}"
    exec "$SPEC_DIR/module_test_manager.sh" test "$MODULE_NAME"
fi