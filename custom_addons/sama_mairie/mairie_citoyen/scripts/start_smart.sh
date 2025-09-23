#!/bin/bash

# Script de démarrage intelligent - choisit automatiquement la meilleure méthode

set -e

PORT="8088"
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log() {
    echo -e "[$(date '+%H:%M:%S')] $1"
}

echo "=========================================="
echo "  DÉMARRAGE INTELLIGENT ODOO"
echo "=========================================="

# Vérification si le serveur est déjà actif
if curl -s --connect-timeout 1 "http://localhost:$PORT" >/dev/null 2>&1; then
    log "${GREEN}✅ Serveur déjà actif sur http://localhost:$PORT${NC}"
    echo "=========================================="
    exit 0
fi

# Vérification des ressources système
log "${BLUE}Analyse des ressources système...${NC}"

# Mémoire disponible
MEM_AVAILABLE=$(free -m | awk 'NR==2{printf "%.0f", $7}')
# Charge CPU
CPU_LOAD=$(uptime | awk -F'load average:' '{ print $2 }' | awk '{ print $1 }' | sed 's/,//')

log "💾 Mémoire disponible: ${MEM_AVAILABLE}MB"
log "⚡ Charge CPU: ${CPU_LOAD}"

# Choix de la méthode de démarrage
if (( $(echo "$MEM_AVAILABLE > 1000" | bc -l) )) && (( $(echo "$CPU_LOAD < 2.0" | bc -l) )); then
    log "${GREEN}🚀 Conditions optimales détectées - Démarrage ultra-rapide${NC}"
    METHOD="start_fast.sh"
elif (( $(echo "$MEM_AVAILABLE > 500" | bc -l) )); then
    log "${YELLOW}⚡ Ressources moyennes - Démarrage optimisé${NC}"
    METHOD="start_optimized.sh"
else
    log "${YELLOW}🐌 Ressources limitées - Démarrage standard${NC}"
    METHOD="start_background.sh"
fi

# Vérification de l'existence du script
if [ ! -f "$METHOD" ]; then
    log "${YELLOW}Script $METHOD non trouvé, utilisation du démarrage rapide${NC}"
    METHOD="start_fast.sh"
fi

# Démarrage
log "${BLUE}Lancement avec $METHOD...${NC}"
start_time=$(date +%s.%N)

if ./"$METHOD"; then
    end_time=$(date +%s.%N)
    duration=$(echo "$end_time - $start_time" | bc)
    log "${GREEN}✅ Démarrage réussi en ${duration}s${NC}"
else
    log "${RED}❌ Échec du démarrage${NC}"
    exit 1
fi

echo "=========================================="
echo -e "🎯 ${GREEN}DÉMARRAGE INTELLIGENT TERMINÉ${NC}"
echo -e "🌐 ${BLUE}http://localhost:$PORT${NC}"
echo -e "📊 Méthode utilisée: ${YELLOW}$METHOD${NC}"
echo "=========================================="