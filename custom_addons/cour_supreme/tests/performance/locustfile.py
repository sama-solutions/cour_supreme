# -*- coding: utf-8 -*-

"""
Tests de charge pour le module Cour Suprême du Sénégal
Utilise Locust pour simuler 500+ utilisateurs simultanés
"""

import json
import random
import time
from locust import HttpUser, task, between, events
import logging

# Configuration du logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class CourSupremeUser(HttpUser):
    """Utilisateur simulé pour les tests de charge"""
    
    wait_time = between(1, 3)  # Attente entre 1 et 3 secondes entre les tâches
    
    def on_start(self):
        """Initialisation de l'utilisateur - Connexion"""
        self.login()
    
    def login(self):
        """Connexion de l'utilisateur"""
        # Simuler différents types d'utilisateurs
        user_types = [
            {"login": "magistrat.test", "password": "test123", "grade": "conseiller"},
            {"login": "greffier.test", "password": "test123", "grade": "greffier"},
            {"login": "president.test", "password": "test123", "grade": "president_chambre"},
        ]
        
        user_data = random.choice(user_types)
        
        # Connexion via l'interface web
        response = self.client.post("/web/login", data={
            "login": user_data["login"],
            "password": user_data["password"],
            "redirect": "/web"
        })
        
        if response.status_code == 200:
            logger.info(f"Connexion réussie pour {user_data['login']}")
            self.user_grade = user_data["grade"]
        else:
            logger.error(f"Échec de connexion pour {user_data['login']}")
    
    @task(3)
    def view_dashboard(self):
        """Consulter le tableau de bord"""
        with self.client.get("/web", catch_response=True) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Dashboard failed: {response.status_code}")
    
    @task(2)
    def view_specialites(self):
        """Consulter les spécialités"""
        with self.client.get("/web#action=cour_supreme_base.action_cour_supreme_specialite", 
                           catch_response=True) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Spécialités failed: {response.status_code}")
    
    @task(2)
    def view_formations(self):
        """Consulter les formations"""
        with self.client.get("/web#action=cour_supreme_base.action_cour_supreme_formation", 
                           catch_response=True) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Formations failed: {response.status_code}")
    
    @task(1)
    def view_users(self):
        """Consulter les utilisateurs (si autorisé)"""
        if hasattr(self, 'user_grade') and self.user_grade in ['president_chambre', 'greffier_chef']:
            with self.client.get("/web#action=cour_supreme_base.action_cour_supreme_users", 
                               catch_response=True) as response:
                if response.status_code == 200:
                    response.success()
                else:
                    response.failure(f"Users failed: {response.status_code}")
    
    @task(1)
    def view_audit_logs(self):
        """Consulter les logs d'audit (si autorisé)"""
        if hasattr(self, 'user_grade') and self.user_grade == 'president_chambre':
            with self.client.get("/web#action=cour_supreme_base.action_cour_supreme_audit_log", 
                               catch_response=True) as response:
                if response.status_code == 200:
                    response.success()
                else:
                    response.failure(f"Audit logs failed: {response.status_code}")


class APIUser(HttpUser):
    """Utilisateur API pour les tests de charge API"""
    
    wait_time = between(0.5, 2)
    
    def on_start(self):
        """Authentification API"""
        self.get_api_token()
    
    def get_api_token(self):
        """Obtenir un token JWT pour l'API"""
        response = self.client.post("/api/v1/auth/login", 
                                  json={
                                      "login": "admin",
                                      "password": "admin"
                                  })
        
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                self.token = data.get('token')
                self.headers = {"Authorization": f"Bearer {self.token}"}
                logger.info("Token API obtenu avec succès")
            else:
                logger.error("Échec d'obtention du token API")
        else:
            logger.error(f"Erreur API login: {response.status_code}")
    
    @task(3)
    def api_get_specialites(self):
        """API: Récupérer les spécialités"""
        if hasattr(self, 'headers'):
            with self.client.get("/api/v1/specialites", 
                               headers=self.headers, 
                               catch_response=True) as response:
                if response.status_code == 200:
                    response.success()
                else:
                    response.failure(f"API specialites failed: {response.status_code}")
    
    @task(2)
    def api_get_formations(self):
        """API: Récupérer les formations"""
        if hasattr(self, 'headers'):
            with self.client.get("/api/v1/formations", 
                               headers=self.headers, 
                               catch_response=True) as response:
                if response.status_code == 200:
                    response.success()
                else:
                    response.failure(f"API formations failed: {response.status_code}")
    
    @task(1)
    def api_get_profile(self):
        """API: Récupérer le profil utilisateur"""
        if hasattr(self, 'headers'):
            with self.client.get("/api/v1/users/profile", 
                               headers=self.headers, 
                               catch_response=True) as response:
                if response.status_code == 200:
                    response.success()
                else:
                    response.failure(f"API profile failed: {response.status_code}")
    
    @task(1)
    def api_health_check(self):
        """API: Vérification de santé"""
        with self.client.get("/api/v1/health", catch_response=True) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"API health failed: {response.status_code}")


# Événements pour collecter des métriques personnalisées
@events.test_start.add_listener
def on_test_start(environment, **kwargs):
    """Début des tests"""
    logger.info("=== DÉBUT DES TESTS DE CHARGE COUR SUPRÊME ===")
    logger.info(f"Nombre d'utilisateurs: {environment.parsed_options.num_users}")
    logger.info(f"Taux de spawn: {environment.parsed_options.spawn_rate}")


@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    """Fin des tests"""
    logger.info("=== FIN DES TESTS DE CHARGE ===")
    
    # Statistiques finales
    stats = environment.stats
    logger.info(f"Requêtes totales: {stats.total.num_requests}")
    logger.info(f"Échecs: {stats.total.num_failures}")
    logger.info(f"Temps de réponse médian: {stats.total.median_response_time}ms")
    logger.info(f"Temps de réponse 95e percentile: {stats.total.get_response_time_percentile(0.95)}ms")


# Configuration pour différents scénarios de test
class MagistratUser(CourSupremeUser):
    """Utilisateur magistrat avec comportement spécifique"""
    weight = 3  # 30% des utilisateurs
    
    def on_start(self):
        self.user_grade = "conseiller"
        super().on_start()


class GreffierUser(CourSupremeUser):
    """Utilisateur greffier avec comportement spécifique"""
    weight = 2  # 20% des utilisateurs
    
    def on_start(self):
        self.user_grade = "greffier"
        super().on_start()


class AdminUser(CourSupremeUser):
    """Utilisateur administrateur avec accès complet"""
    weight = 1  # 10% des utilisateurs
    
    def on_start(self):
        self.user_grade = "administrateur"
        super().on_start()
    
    @task(1)
    def view_security_policies(self):
        """Consulter les politiques de sécurité"""
        with self.client.get("/web#action=cour_supreme_security.action_security_policy", 
                           catch_response=True) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Security policies failed: {response.status_code}")


# Scénarios de test spécialisés
class StressTestUser(HttpUser):
    """Utilisateur pour tests de stress intensifs"""
    wait_time = between(0.1, 0.5)  # Très rapide
    
    @task
    def rapid_requests(self):
        """Requêtes rapides pour tester les limites"""
        endpoints = [
            "/web/health",
            "/api/v1/health",
            "/web/static/src/css/base.css",
            "/web/static/src/js/boot.js"
        ]
        
        endpoint = random.choice(endpoints)
        with self.client.get(endpoint, catch_response=True) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Stress test failed: {response.status_code}")


if __name__ == "__main__":
    # Configuration pour exécution directe
    import os
    os.system("locust -f locustfile.py --host=http://localhost:8069")