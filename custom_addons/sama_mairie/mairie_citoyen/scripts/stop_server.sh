#!/bin/bash

# Script pour arrêter le serveur Odoo

echo "=========================================="
echo "  ARRÊT DU SERVEUR ODOO"
echo "=========================================="

# Fonction pour afficher les messages avec timestamp
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1"
}

# Vérifier s'il y a un fichier PID
if [ -f "scripts_temp/odoo.pid" ]; then
    PID=$(cat scripts_temp/odoo.pid)
    log "PID trouvé: $PID"
    
    # Vérifier si le processus existe
    if kill -0 $PID 2>/dev/null; then
        log "Arrêt du processus Odoo (PID: $PID)..."
        kill -TERM $PID
        
        # Attendre que le processus s'arrête
        for i in {1..10}; do
            if ! kill -0 $PID 2>/dev/null; then
                log "✅ Processus arrêté avec succès"
                break
            fi
            sleep 1
        done
        
        # Si le processus ne s'arrête pas, forcer l'arrêt
        if kill -0 $PID 2>/dev/null; then
            log "Arrêt forcé du processus..."
            kill -KILL $PID
        fi
    else
        log "Le processus avec PID $PID n'existe plus"
    fi
    
    # Supprimer le fichier PID
    rm -f scripts_temp/odoo.pid
else
    log "Aucun fichier PID trouvé"
fi

# Arrêter tous les processus Odoo sur le port 8088
log "Arrêt de tous les processus sur le port 8088..."
fuser -k 8088/tcp 2>/dev/null || true

# Vérifier que le port est libre
sleep 2
if lsof -i :8088 >/dev/null 2>&1; then
    log "⚠️  Le port 8088 est encore utilisé"
    lsof -i :8088
else
    log "✅ Port 8088 libéré"
fi

echo "=========================================="
log "Arrêt terminé"
echo "=========================================="