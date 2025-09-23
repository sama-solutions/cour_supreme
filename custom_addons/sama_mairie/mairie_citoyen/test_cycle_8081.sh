#!/bin/bash

# Script de cycle de test automatique pour le module mairie_citoyen
# Port: 8081
# Cycle: démarrage -> test -> revue des logs -> correction -> redémarrage

set -e

# Configuration
MODULE_PATH="/home/grand-as/psagsn/custom_addons/mairie_citoyen"
LOG_DIR="$MODULE_PATH/scripts_temp/logs"
PORT="8081"
DB_NAME="mairie_citoyen_test_8081"

# Couleurs pour les messages
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

echo -e "${BLUE}=== Cycle de Test Automatique - Module Mairie Citoyen ===${NC}"
echo -e "${BLUE}Port: $PORT | Base: $DB_NAME${NC}"
echo ""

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

log_success() {
    echo -e "${CYAN}[SUCCESS]${NC} $1"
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
    local critical_errors=$(grep -i "error\|exception\|traceback\|failed\|critical" "$log_file" | grep -v "WARNING" | tail -10)
    local warnings=$(grep -i "warning" "$log_file" | tail -5)
    local module_errors=$(grep -i "mairie_citoyen.*error" "$log_file")
    
    # Vérifier les erreurs critiques
    if [ ! -z "$critical_errors" ]; then
        echo -e "${RED}Erreurs critiques détectées:${NC}"
        echo "$critical_errors"
        echo ""
        return 1
    fi
    
    # Vérifier les erreurs spécifiques au module
    if [ ! -z "$module_errors" ]; then
        echo -e "${RED}Erreurs du module mairie_citoyen:${NC}"
        echo "$module_errors"
        echo ""
        return 1
    fi
    
    # Afficher les avertissements
    if [ ! -z "$warnings" ]; then
        echo -e "${YELLOW}Avertissements détectés:${NC}"
        echo "$warnings"
        echo ""
    fi
    
    # Vérifier si le module est bien installé
    local module_installed=$(grep -i "mairie_citoyen.*installed" "$log_file")
    if [ ! -z "$module_installed" ]; then
        log_success "Module installé avec succès"
        echo "$module_installed"
        echo ""
        return 0
    else
        log_warning "Installation du module non confirmée dans les logs"
        return 1
    fi
}

# Fonction pour tester l'accès au serveur et aux données
test_server_and_data() {
    log_info "Test de l'accès au serveur et aux données..."
    
    # Test de base - page d'accueil
    local home_response=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:$PORT)
    if [ "$home_response" = "200" ]; then
        log_success "Serveur accessible (code: $home_response)"
    else
        log_error "Serveur non accessible (code: $home_response)"
        return 1
    fi
    
    # Test de l'interface d'administration
    local admin_response=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:$PORT/web/database/manager)
    if [ "$admin_response" = "200" ]; then
        log_success "Interface d'administration accessible"
    else
        log_warning "Interface d'administration non accessible (code: $admin_response)"
    fi
    
    # Test de connexion à la base de données
    log_info "Test de la base de données..."
    if PGPASSWORD=odoo psql -h localhost -U odoo -d $DB_NAME -c "SELECT count(*) FROM mairie_citoyen;" > /dev/null 2>&1; then
        local citoyen_count=$(PGPASSWORD=odoo psql -h localhost -U odoo -d $DB_NAME -t -c "SELECT count(*) FROM mairie_citoyen;" 2>/dev/null | xargs)
        log_success "Base de données accessible - $citoyen_count citoyens trouvés"
    else
        log_error "Impossible d'accéder à la base de données ou table mairie_citoyen"
        return 1
    fi
    
    # Test des données de démonstration
    if [ "$citoyen_count" -gt 0 ]; then
        log_success "Données de démonstration importées avec succès"
        
        # Vérifier les cartes
        local carte_count=$(PGPASSWORD=odoo psql -h localhost -U odoo -d $DB_NAME -t -c "SELECT count(*) FROM mairie_carte;" 2>/dev/null | xargs)
        log_info "Nombre de cartes créées: $carte_count"
        
        # Vérifier le dashboard
        local dashboard_count=$(PGPASSWORD=odoo psql -h localhost -U odoo -d $DB_NAME -t -c "SELECT count(*) FROM mairie_dashboard;" 2>/dev/null | xargs)
        log_info "Nombre de dashboards: $dashboard_count"
    else
        log_warning "Aucune donnée de démonstration trouvée"
    fi
    
    return 0
}

# Fonction pour afficher un résumé des tests
show_test_summary() {
    echo ""
    echo -e "${BLUE}=== RÉSUMÉ DES TESTS ===${NC}"
    
    # Informations sur le serveur
    echo -e "${CYAN}Serveur:${NC}"
    echo "  - URL: http://localhost:$PORT"
    echo "  - Base de données: $DB_NAME"
    echo "  - Logs: $LOG_DIR/odoo_startup.log"
    
    # Statistiques de la base de données
    if PGPASSWORD=odoo psql -h localhost -U odoo -d $DB_NAME -c "SELECT 1;" > /dev/null 2>&1; then
        echo -e "${CYAN}Base de données:${NC}"
        local citoyen_count=$(PGPASSWORD=odoo psql -h localhost -U odoo -d $DB_NAME -t -c "SELECT count(*) FROM mairie_citoyen;" 2>/dev/null | xargs)
        local carte_count=$(PGPASSWORD=odoo psql -h localhost -U odoo -d $DB_NAME -t -c "SELECT count(*) FROM mairie_carte;" 2>/dev/null | xargs)
        echo "  - Citoyens: $citoyen_count"
        echo "  - Cartes: $carte_count"
    fi
    
    echo ""
}

# Fonction principale de cycle de test
run_test_cycle() {
    local cycle_num=$1
    
    echo -e "${BLUE}=== CYCLE $cycle_num ===${NC}"
    
    # 1. Arrêter le serveur précédent
    log_info "Arrêt du serveur précédent..."
    ./stop_odoo_8081.sh
    
    # 2. Démarrer le serveur
    log_info "Démarrage du serveur..."
    if ./start_odoo_8081.sh; then
        log_success "Démarrage réussi"
    else
        log_error "Échec du démarrage"
        return 1
    fi
    
    # 3. Attendre un peu pour que le serveur démarre complètement
    log_info "Attente du démarrage complet (15 secondes)..."
    sleep 15
    
    # 4. Analyser les logs
    if analyze_logs; then
        log_success "Analyse des logs: OK"
        
        # 5. Tester le serveur et les données
        if test_server_and_data; then
            log_success "Test du serveur et des données: OK"
            show_test_summary
            log_success "=== CYCLE $cycle_num RÉUSSI ==="
            return 0
        else
            log_error "Test du serveur et des données: ÉCHEC"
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

# Fonction pour nettoyer les logs
clean_logs() {
    log_info "Nettoyage des logs..."
    rm -f "$LOG_DIR"/*.log
    rm -f "$LOG_DIR"/*.pid
    rm -f "$LOG_DIR"/*.conf
    log_success "Logs nettoyés"
}

# Fonction pour tester plusieurs cycles
run_multiple_cycles() {
    local max_cycles=${1:-3}
    local success_count=0
    
    echo -e "${BLUE}=== TEST DE $max_cycles CYCLES ===${NC}"
    
    for i in $(seq 1 $max_cycles); do
        echo ""
        if run_test_cycle $i; then
            ((success_count++))
        else
            log_error "Arrêt après l'échec du cycle $i"
            break
        fi
        
        if [ $i -lt $max_cycles ]; then
            log_info "Pause de 5 secondes avant le cycle suivant..."
            sleep 5
        fi
    done
    
    echo ""
    echo -e "${BLUE}=== RÉSULTAT FINAL ===${NC}"
    echo -e "${CYAN}Cycles réussis: $success_count/$max_cycles${NC}"
    
    if [ $success_count -eq $max_cycles ]; then
        log_success "TOUS LES CYCLES ONT RÉUSSI !"
        return 0
    else
        log_error "CERTAINS CYCLES ONT ÉCHOUÉ"
        return 1
    fi
}

# Menu principal
case "${1:-}" in
    "cycle")
        run_test_cycle 1
        ;;
    "multi")
        run_multiple_cycles ${2:-3}
        ;;
    "logs")
        show_live_logs
        ;;
    "analyze")
        analyze_logs
        ;;\n    "test")
        test_server_and_data
        ;;
    "clean")
        clean_logs
        ;;
    "summary")
        show_test_summary
        ;;
    *)
        echo "Usage: $0 {cycle|multi|logs|analyze|test|clean|summary}"
        echo ""
        echo "  cycle     - Exécute un cycle complet de test"
        echo "  multi [N] - Exécute N cycles de test (défaut: 3)"
        echo "  logs      - Affiche les logs en temps réel"
        echo "  analyze   - Analyse les logs pour détecter les erreurs"
        echo "  test      - Teste l'accès au serveur et aux données"
        echo "  clean     - Nettoie les logs et fichiers temporaires"
        echo "  summary   - Affiche un résumé de l'état actuel"
        echo ""
        echo "Exemples d'utilisation:"
        echo "  $0 cycle        # Lance un cycle de test complet"
        echo "  $0 multi 5      # Lance 5 cycles de test"
        echo "  $0 logs         # Affiche les logs en temps réel"
        echo "  $0 clean        # Nettoie les logs"
        exit 1
        ;;\nesac