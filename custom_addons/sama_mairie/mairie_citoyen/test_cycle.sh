#!/bin/bash

# Script de cycle de test pour le module mairie_citoyen
# Cycle: démarrage -> test -> revue des logs -> correction -> redémarrage

set -e

# Configuration
MODULE_PATH="/home/grand-as/psagsn/custom_addons/mairie_citoyen"
LOG_DIR="$MODULE_PATH/scripts/logs"
PORT="8083"

# Couleurs pour les messages
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}=== Cycle de Test - Module Mairie Citoyen ===${NC}"

# Fonction pour afficher les messages
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Fonction pour analyser les logs et détecter les erreurs
analyze_logs() {
    local log_file="$LOG_DIR/odoo_startup.log"
    
    if [ ! -f "$log_file" ]; then
        log_error "Fichier de log non trouvé: $log_file"
        return 1
    fi
    
    echo -e "${BLUE}=== Analyse des logs ===${NC}"
    
    # Rechercher les erreurs critiques
    local errors=$(grep -i "error\|exception\|traceback\|failed" "$log_file" | tail -10)
    local warnings=$(grep -i "warning" "$log_file" | tail -5)
    
    if [ ! -z "$errors" ]; then
        echo -e "${RED}Erreurs détectées:${NC}"
        echo "$errors"
        echo ""
        return 1
    fi
    
    if [ ! -z "$warnings" ]; then
        echo -e "${YELLOW}Avertissements détectés:${NC}"
        echo "$warnings"
        echo ""
    fi
    
    # Vérifier si le module est bien installé
    local module_installed=$(grep -i "mairie_citoyen.*installed" "$log_file")
    if [ ! -z "$module_installed" ]; then
        log_info "Module installé avec succès"
        return 0
    else
        log_warning "Installation du module non confirmée dans les logs"
        return 1
    fi
}

# Fonction pour tester l'accès au serveur
test_server() {
    log_info "Test de l'accès au serveur..."
    
    # Test de base - page d'accueil
    if curl -s -o /dev/null -w "%{http_code}" http://localhost:$PORT | grep -q "200"; then
        log_info "Serveur accessible"
    else
        log_error "Serveur non accessible"
        return 1
    fi
    
    # Test de l'interface d'administration (si accessible)
    local admin_response=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:$PORT/web/database/manager)
    if [ "$admin_response" = "200" ]; then
        log_info "Interface d'administration accessible"
    else
        log_warning "Interface d'administration non accessible (code: $admin_response)"
    fi
    
    return 0
}

# Fonction principale de cycle de test
run_test_cycle() {
    local cycle_num=$1
    
    echo -e "${BLUE}=== CYCLE $cycle_num ===${NC}"
    
    # 1. Arrêter le serveur précédent
    log_info "Arrêt du serveur précédent..."
    ./stop_odoo_test.sh
    
    # 2. Démarrer le serveur
    log_info "Démarrage du serveur..."
    ./start_odoo_test.sh
    
    # 3. Attendre un peu pour que le serveur démarre complètement
    log_info "Attente du démarrage complet (30 secondes)..."
    sleep 30
    
    # 4. Analyser les logs
    if analyze_logs; then
        log_info "Analyse des logs: OK"
        
        # 5. Tester le serveur
        if test_server; then
            log_info "Test du serveur: OK"
            log_info "=== CYCLE $cycle_num RÉUSSI ==="
            return 0
        else
            log_error "Test du serveur: ÉCHEC"
        fi
    else
        log_error "Analyse des logs: ERREURS DÉTECTÉES"
    fi
    
    log_error "=== CYCLE $cycle_num ÉCHOUÉ ==="
    return 1
}

# Fonction pour afficher les logs en temps réel
show_live_logs() {
    local log_file="$LOG_DIR/odoo_startup.log"
    
    if [ -f "$log_file" ]; then
        echo -e "${BLUE}=== Logs en temps réel (Ctrl+C pour arrêter) ===${NC}"
        tail -f "$log_file"
    else
        log_error "Fichier de log non trouvé"
    fi
}

# Menu principal
case "${1:-}" in
    "cycle")
        run_test_cycle 1
        ;;
    "logs")
        show_live_logs
        ;;
    "analyze")
        analyze_logs
        ;;
    "test")
        test_server
        ;;
    *)
        echo "Usage: $0 {cycle|logs|analyze|test}"
        echo ""
        echo "  cycle   - Exécute un cycle complet de test"
        echo "  logs    - Affiche les logs en temps réel"
        echo "  analyze - Analyse les logs pour détecter les erreurs"
        echo "  test    - Teste l'accès au serveur"
        echo ""
        echo "Exemple d'utilisation:"
        echo "  $0 cycle    # Lance un cycle de test complet"
        echo "  $0 logs     # Affiche les logs en temps réel"
        exit 1
        ;;
esac