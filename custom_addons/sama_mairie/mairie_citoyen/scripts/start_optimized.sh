#!/bin/bash

# Script de démarrage optimisé pour réduire le temps de démarrage

set -e

# Configuration
ODOO_PATH="/var/odoo/odoo18"
VENV_PATH="/home/grand-as/odoo-venv"
DB_NAME="mairie_production"
DB_USER="odoo"
DB_PASSWORD="odoo"
PORT="8088"
MODULE_PATH="/home/grand-as/psagsn/custom_addons"

# Couleurs pour les messages
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Fonction pour afficher les messages avec timestamp
log() {
    echo -e "[$(date '+%Y-%m-%d %H:%M:%S')] $1"
}

echo "=========================================="
echo "  DÉMARRAGE OPTIMISÉ ODOO"
echo "=========================================="

# 1. Arrêt rapide des processus existants
log "${YELLOW}Arrêt des processus Odoo existants...${NC}"
fuser -k ${PORT}/tcp 2>/dev/null || true
sleep 1

# 2. Activation rapide de l'environnement virtuel
log "${BLUE}Activation de l'environnement virtuel...${NC}"
source "$VENV_PATH/bin/activate"

# 3. Configuration PostgreSQL
export PGPASSWORD="$DB_PASSWORD"

# 4. Vérification rapide de la base de données
log "${BLUE}Vérification de la base de données...${NC}"
if ! psql -h localhost -U "$DB_USER" -d "$DB_NAME" -c "SELECT 1;" >/dev/null 2>&1; then
    log "${RED}❌ Base de données non accessible${NC}"
    exit 1
fi

# 5. Création du répertoire de logs
mkdir -p scripts_temp/logs

# 6. Démarrage optimisé avec paramètres de performance
log "${GREEN}Démarrage du serveur Odoo optimisé...${NC}"

# Paramètres d'optimisation :
# --workers=0 : Mode développement (plus rapide)
# --max-cron-threads=0 : Désactive les crons (plus rapide)
# --without-demo=all : Pas de données de démo
# --log-level=warn : Moins de logs
# --no-database-list : Cache la liste des DB
# --db-filter : Filtre strict sur la DB

LOG_FILE="scripts_temp/logs/odoo_optimized_$(date +%Y%m%d_%H%M%S).log"

nohup python "$ODOO_PATH/odoo-bin" \
    --database="$DB_NAME" \
    --addons-path="$ODOO_PATH/addons,$ODOO_PATH/odoo/addons,$MODULE_PATH" \
    --xmlrpc-port="$PORT" \
    --log-level=warn \
    --workers=0 \
    --max-cron-threads=0 \
    --without-demo=all \
    --no-database-list \
    --db-filter="^${DB_NAME}$" \
    --db_user="$DB_USER" \
    --db_password="$DB_PASSWORD" \
    --limit-time-cpu=600 \
    --limit-time-real=1200 \
    --limit-memory-soft=2147483648 \
    --limit-memory-hard=2684354560 \
    > "$LOG_FILE" 2>&1 &

SERVER_PID=$!

# 7. Sauvegarde du PID
echo $SERVER_PID > scripts_temp/odoo_server.pid

log "${GREEN}✅ Serveur Odoo démarré en arrière-plan${NC}"
log "${BLUE}PID: $SERVER_PID${NC}"
log "${BLUE}URL: http://localhost:$PORT${NC}"

# 8. Attente optimisée du démarrage
log "${YELLOW}Attente du démarrage du serveur...${NC}"
TIMEOUT=30
COUNTER=0

while [ $COUNTER -lt $TIMEOUT ]; do
    if curl -s --connect-timeout 2 "http://localhost:$PORT" >/dev/null 2>&1; then
        log "${GREEN}✅ Serveur accessible sur http://localhost:$PORT${NC}"
        break
    fi
    
    # Vérification que le processus est toujours actif
    if ! kill -0 $SERVER_PID 2>/dev/null; then
        log "${RED}❌ Le processus serveur s'est arrêté${NC}"
        log "${YELLOW}Dernières lignes du log:${NC}"
        tail -10 "$LOG_FILE"
        exit 1
    fi
    
    echo -n "."
    sleep 1
    COUNTER=$((COUNTER + 1))
done

if [ $COUNTER -eq $TIMEOUT ]; then
    log "${RED}❌ Timeout: Le serveur n'a pas démarré dans les $TIMEOUT secondes${NC}"
    log "${YELLOW}Dernières lignes du log:${NC}"
    tail -20 "$LOG_FILE"
    exit 1
fi

echo ""
echo "=========================================="
echo "  SERVEUR ODOO DÉMARRÉ AVEC SUCCÈS"
echo "=========================================="
echo -e "🌐 URL: ${GREEN}http://localhost:$PORT${NC}"
echo -e "📊 Base de données: ${BLUE}$DB_NAME${NC}"
echo -e "🔑 Login: ${YELLOW}admin / admin${NC}"
echo -e "📋 PID: ${BLUE}$SERVER_PID${NC}"
echo -e "📄 Logs: ${BLUE}$LOG_FILE${NC}"
echo ""
echo -e "📦 ${GREEN}Module mairie_citoyen déjà installé et prêt !${NC}"
echo ""
echo -e "🛑 Pour arrêter le serveur:"
echo -e "  ${YELLOW}./scripts_temp/stop_server.sh${NC}"
echo -e "  ${YELLOW}ou: kill $SERVER_PID${NC}"
echo "=========================================="