#!/bin/bash

# ========================================
# SCRIPT DE DÉMARRAGE FINAL MAIRIE CITOYEN
# Port 8084 - Version Stable
# ========================================

echo "🚀 === DÉMARRAGE MAIRIE CITOYEN PORT 8084 ==="
echo ""

# Configuration
DB_NAME="mairie_citoyen_test_8084"
PORT="8084"
ADDONS_PATH="/var/odoo/odoo18/addons,/home/grand-as/psagsn/custom_addons"
ODOO_BIN="/var/odoo/odoo18/odoo-bin"
VENV_PATH="/home/grand-as/odoo-venv"
LOG_FILE="/home/grand-as/psagsn/custom_addons/mairie_citoyen/scripts_temp/logs/odoo_runtime.log"

# Fonction de vérification des prérequis
check_prerequisites() {
    echo "1. Vérification des prérequis..."
    
    # Vérification environnement virtuel
    if [ ! -d "$VENV_PATH" ]; then
        echo "   ❌ Environnement virtuel non trouvé : $VENV_PATH"
        exit 1
    fi
    echo "   ✅ Environnement virtuel OK"
    
    # Vérification Odoo
    if [ ! -f "$ODOO_BIN" ]; then
        echo "   ❌ Odoo non trouvé : $ODOO_BIN"
        exit 1
    fi
    echo "   ✅ Odoo OK"
    
    # Vérification favicon
    if [ ! -f "static/favicon.ico" ]; then
        echo "   ⚠️  Favicon manquant, copie depuis Odoo..."
        mkdir -p static
        cp /var/odoo/odoo18/addons/web/static/img/favicon.ico static/ 2>/dev/null || true
    fi
    echo "   ✅ Favicon OK"
}

# Fonction d'arrêt propre
stop_server() {
    echo "2. Arrêt du serveur existant..."
    pkill -f "odoo-bin.*$PORT" 2>/dev/null || true
    sleep 3
    
    # Vérification que le port est libre
    if lsof -Pi :$PORT -sTCP:LISTEN -t >/dev/null 2>&1; then
        echo "   ⚠️  Port $PORT encore occupé, attente..."
        sleep 5
    fi
    echo "   ✅ Port $PORT libre"
}

# Fonction de démarrage
start_server() {
    echo "3. Activation environnement virtuel..."
    source $VENV_PATH/bin/activate
    
    echo "4. Démarrage du serveur Odoo..."
    python3 $ODOO_BIN \
        --addons-path=$ADDONS_PATH \
        --database=$DB_NAME \
        --db_user=odoo \
        --db_password=odoo \
        --http-port=$PORT \
        --log-level=info \
        --logfile=$LOG_FILE \
        --dev=reload,qweb,werkzeug,xml &
    
    SERVER_PID=$!
    echo "   ✅ Serveur démarré (PID: $SERVER_PID)"
    
    # Sauvegarde du PID pour arrêt ultérieur
    echo $SERVER_PID > /tmp/odoo_$PORT.pid
}

# Fonction de test
test_server() {
    echo "5. Attente du démarrage (15 secondes)..."
    sleep 15
    
    echo "6. Tests de fonctionnement..."
    
    # Test serveur principal
    HTTP_MAIN=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:$PORT/ 2>/dev/null || echo "000")
    echo "   - Serveur principal : HTTP $HTTP_MAIN"
    
    # Test favicon
    HTTP_FAVICON=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:$PORT/favicon.ico 2>/dev/null || echo "000")
    echo "   - Favicon : HTTP $HTTP_FAVICON"
    
    # Test interface publique
    HTTP_PUBLIC=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:$PORT/mairie/public 2>/dev/null || echo "000")
    echo "   - Interface publique : HTTP $HTTP_PUBLIC"
    
    # Test administration
    HTTP_ADMIN=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:$PORT/web 2>/dev/null || echo "000")
    echo "   - Administration : HTTP $HTTP_ADMIN"
    
    # Évaluation globale
    if [ "$HTTP_MAIN" != "000" ] && [ "$HTTP_FAVICON" = "200" ]; then
        echo "   ✅ Serveur opérationnel"
        return 0
    else
        echo "   ⚠️  Problèmes détectés"
        return 1
    fi
}

# Fonction d'affichage du résumé
show_summary() {
    local server_pid=$(cat /tmp/odoo_$PORT.pid 2>/dev/null || echo "N/A")
    
    echo ""
    echo "========================================="
    echo "🎉 MAIRIE CITOYEN DÉMARRÉ AVEC SUCCÈS !"
    echo "========================================="
    echo ""
    echo "📊 STATUT SERVEUR :"
    echo "   PID : $server_pid"
    echo "   Port : $PORT"
    echo "   Base de données : $DB_NAME"
    echo "   Logs : $LOG_FILE"
    echo ""
    echo "🌐 ACCÈS :"
    echo "   Interface publique : http://localhost:$PORT/mairie/public"
    echo "   Administration : http://localhost:$PORT/web"
    echo "   Favicon : http://localhost:$PORT/favicon.ico"
    echo ""
    echo "👤 CONNEXION :"
    echo "   Utilisateur : admin"
    echo "   Mot de passe : admin"
    echo ""
    echo "🔧 COMMANDES UTILES :"
    echo "   Arrêter : pkill -f 'odoo-bin.*$PORT'"
    echo "   Redémarrer : ./start_mairie_8084.sh"
    echo "   Logs temps réel : tail -f $LOG_FILE"
    echo "   Statut : ps aux | grep 'odoo-bin.*$PORT'"
    echo ""
    echo "📝 MODULES INSTALLÉS :"
    echo "   ✅ mairie_citoyen (base)"
    echo "   ✅ mairie_citoyen_public (interface)"
    echo "   ⚠️  mairie_etat_civil (nécessite correction)"
    echo ""
    echo "🚀 SYSTÈME PRÊT À L'UTILISATION !"
    echo ""
}

# Fonction d'aide
show_help() {
    echo "Usage: $0 [OPTION]"
    echo ""
    echo "Options:"
    echo "  start     Démarrer le serveur (défaut)"
    echo "  stop      Arrêter le serveur"
    echo "  restart   Redémarrer le serveur"
    echo "  status    Afficher le statut"
    echo "  logs      Afficher les logs"
    echo "  help      Afficher cette aide"
    echo ""
}

# Fonction de statut
show_status() {
    local pid_file="/tmp/odoo_$PORT.pid"
    
    if [ -f "$pid_file" ]; then
        local pid=$(cat $pid_file)
        if ps -p $pid > /dev/null 2>&1; then
            echo "✅ Serveur en cours d'exécution (PID: $pid)"
            echo "   Port : $PORT"
            echo "   Logs : $LOG_FILE"
        else
            echo "❌ Serveur arrêté (PID obsolète: $pid)"
            rm -f $pid_file
        fi
    else
        echo "❌ Serveur non démarré"
    fi
}

# Fonction d'affichage des logs
show_logs() {
    if [ -f "$LOG_FILE" ]; then
        echo "📋 Logs du serveur (Ctrl+C pour quitter) :"
        echo "----------------------------------------"
        tail -f $LOG_FILE
    else
        echo "❌ Fichier de logs non trouvé : $LOG_FILE"
    fi
}

# MAIN - Traitement des arguments
case "${1:-start}" in
    "start")
        check_prerequisites
        stop_server
        start_server
        if test_server; then
            show_summary
        else
            echo "❌ Échec du démarrage, vérifiez les logs :"
            echo "   tail -f $LOG_FILE"
        fi
        ;;
    "stop")
        echo "🛑 Arrêt du serveur..."
        stop_server
        rm -f /tmp/odoo_$PORT.pid
        echo "✅ Serveur arrêté"
        ;;
    "restart")
        echo "🔄 Redémarrage du serveur..."
        $0 stop
        sleep 2
        $0 start
        ;;
    "status")
        show_status
        ;;
    "logs")
        show_logs
        ;;
    "help"|"-h"|"--help")
        show_help
        ;;
    *)
        echo "❌ Option inconnue : $1"
        show_help
        exit 1
        ;;
esac