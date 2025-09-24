#!/bin/bash

# Script de démarrage rapide pour le développement
# Cour Suprême du Sénégal - Module Odoo 18 CE

set -e

echo "🏛️  Démarrage du module Cour Suprême du Sénégal"
echo "================================================"

# Couleurs pour l'affichage
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ODOO_CONFIG="$PROJECT_DIR/config/odoo.conf"
DB_NAME="cour_supreme_dev"

echo -e "${BLUE}Répertoire du projet:${NC} $PROJECT_DIR"

# Fonction pour afficher les messages
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Vérification des prérequis
check_prerequisites() {
    log_info "Vérification des prérequis..."
    
    # Vérifier Docker
    if command -v docker &> /dev/null; then
        log_success "Docker trouvé"
    else
        log_error "Docker n'est pas installé"
        exit 1
    fi
    
    # Vérifier Docker Compose
    if command -v docker-compose &> /dev/null; then
        log_success "Docker Compose trouvé"
    else
        log_error "Docker Compose n'est pas installé"
        exit 1
    fi
    
    # Vérifier la structure du projet
    if [ -f "$PROJECT_DIR/docker-compose.yml" ]; then
        log_success "Configuration Docker trouvée"
    else
        log_error "Fichier docker-compose.yml non trouvé"
        exit 1
    fi
}

# Création du fichier de configuration Odoo
create_odoo_config() {
    if [ ! -f "$ODOO_CONFIG" ]; then
        log_info "Création du fichier de configuration Odoo..."
        cp "$PROJECT_DIR/config/odoo.conf.example" "$ODOO_CONFIG"
        log_success "Fichier de configuration créé"
    else
        log_info "Fichier de configuration Odoo existant"
    fi
}

# Démarrage des services Docker
start_services() {
    log_info "Démarrage des services Docker..."
    
    cd "$PROJECT_DIR"
    
    # Arrêter les services existants
    docker-compose down 2>/dev/null || true
    
    # Démarrer les services
    docker-compose up -d db redis
    
    log_info "Attente du démarrage de PostgreSQL..."
    sleep 10
    
    # Vérifier que PostgreSQL est prêt
    until docker-compose exec db pg_isready -U odoo -d $DB_NAME; do
        log_info "Attente de PostgreSQL..."
        sleep 2
    done
    
    log_success "PostgreSQL est prêt"
    
    # Démarrer Odoo
    log_info "Démarrage d'Odoo..."
    docker-compose up -d odoo
    
    log_info "Attente du démarrage d'Odoo..."
    sleep 15
}

# Installation du module
install_module() {
    log_info "Installation du module cour_supreme_base..."
    
    cd "$PROJECT_DIR"
    
    # Installer le module via Docker
    docker-compose exec odoo odoo -c /etc/odoo/odoo.conf -d $DB_NAME -i cour_supreme_base --stop-after-init
    
    if [ $? -eq 0 ]; then
        log_success "Module installé avec succès"
    else
        log_error "Erreur lors de l'installation du module"
        exit 1
    fi
}

# Démarrage final d'Odoo
start_odoo() {
    log_info "Démarrage final d'Odoo..."
    
    cd "$PROJECT_DIR"
    docker-compose restart odoo
    
    log_info "Attente du démarrage complet..."
    sleep 10
    
    # Vérifier qu'Odoo répond
    if curl -f http://localhost:8069/web/health &>/dev/null; then
        log_success "Odoo est accessible"
    else
        log_warning "Odoo pourrait ne pas être complètement démarré"
    fi
}

# Affichage des informations de connexion
show_connection_info() {
    echo ""
    echo "🎉 Installation terminée !"
    echo "========================="
    echo ""
    echo -e "${GREEN}URL d'accès:${NC} http://localhost:8069"
    echo -e "${GREEN}Base de données:${NC} $DB_NAME"
    echo -e "${GREEN}Utilisateur:${NC} admin"
    echo -e "${GREEN}Mot de passe:${NC} admin"
    echo ""
    echo -e "${BLUE}Services disponibles:${NC}"
    echo "  - Odoo: http://localhost:8069"
    echo "  - Grafana: http://localhost:3000 (admin/admin_dev_password)"
    echo "  - Prometheus: http://localhost:9090"
    echo ""
    echo -e "${YELLOW}Commandes utiles:${NC}"
    echo "  - Voir les logs: docker-compose logs -f odoo"
    echo "  - Arrêter: docker-compose down"
    echo "  - Redémarrer: docker-compose restart"
    echo ""
}

# Menu principal
show_menu() {
    echo ""
    echo "Que souhaitez-vous faire ?"
    echo "1) Installation complète (recommandé)"
    echo "2) Démarrer les services seulement"
    echo "3) Installer le module seulement"
    echo "4) Afficher les logs"
    echo "5) Arrêter les services"
    echo "6) Quitter"
    echo ""
    read -p "Votre choix (1-6): " choice
    
    case $choice in
        1)
            full_installation
            ;;
        2)
            start_services
            show_connection_info
            ;;
        3)
            install_module
            ;;
        4)
            docker-compose logs -f odoo
            ;;
        5)
            docker-compose down
            log_success "Services arrêtés"
            ;;
        6)
            exit 0
            ;;
        *)
            log_error "Choix invalide"
            show_menu
            ;;
    esac
}

# Installation complète
full_installation() {
    check_prerequisites
    create_odoo_config
    start_services
    install_module
    start_odoo
    show_connection_info
}

# Point d'entrée principal
main() {
    if [ "$1" = "--auto" ]; then
        full_installation
    else
        show_menu
    fi
}

# Gestion des signaux
trap 'log_info "Arrêt du script..."; exit 0' INT TERM

# Exécution
main "$@"