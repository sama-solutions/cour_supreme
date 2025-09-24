# -*- coding: utf-8 -*-

import logging
from odoo import api, SUPERUSER_ID
from cryptography.fernet import Fernet
import base64
import os

_logger = logging.getLogger(__name__)


def post_init_hook(cr, registry):
    """Hook exécuté après l'installation du module de sécurité"""
    _logger.info("=== Configuration post-installation du module Sécurité ===")
    
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    # Génération des clés de chiffrement
    _generate_encryption_keys(env)
    
    # Configuration de la sécurité avancée
    _configure_advanced_security(env)
    
    # Initialisation du cache Redis
    _initialize_redis_cache(env)
    
    # Configuration des politiques de sécurité
    _configure_security_policies(env)
    
    _logger.info("=== Installation du module Sécurité terminée ===")


def _generate_encryption_keys(env):
    """Génère les clés de chiffrement nécessaires"""
    _logger.info("Génération des clés de chiffrement...")
    
    Config = env['cour.supreme.config']
    
    # Clé principale de chiffrement AES-256
    master_key = Fernet.generate_key()
    Config.set_param(
        'cour_supreme.encryption.master_key',
        base64.b64encode(master_key).decode(),
        'string',
        'Clé principale de chiffrement AES-256 (base64)',
        'cour_supreme_security'
    )
    
    # Clé pour les tokens JWT
    jwt_secret = base64.b64encode(os.urandom(64)).decode()
    Config.set_param(
        'cour_supreme.jwt.secret_key',
        jwt_secret,
        'string',
        'Clé secrète pour les tokens JWT',
        'cour_supreme_security'
    )
    
    # Salt pour les mots de passe
    password_salt = base64.b64encode(os.urandom(32)).decode()
    Config.set_param(
        'cour_supreme.password.salt',
        password_salt,
        'string',
        'Salt pour le hachage des mots de passe',
        'cour_supreme_security'
    )
    
    _logger.info("Clés de chiffrement générées avec succès")


def _configure_advanced_security(env):
    """Configure les paramètres de sécurité avancée"""
    _logger.info("Configuration de la sécurité avancée...")
    
    Config = env['cour.supreme.config']
    
    security_params = [
        # Authentification multi-facteurs
        ('cour_supreme.mfa.enabled', 'true', 'boolean', 'Activation MFA'),
        ('cour_supreme.mfa.mandatory_roles', '["premier_president", "administrateur"]', 'json', 'Rôles MFA obligatoire'),
        ('cour_supreme.mfa.token_validity', '300', 'integer', 'Validité token MFA (secondes)'),
        
        # Sessions
        ('cour_supreme.session.timeout', '28800', 'integer', 'Timeout session (8h)'),
        ('cour_supreme.session.max_concurrent', '3', 'integer', 'Sessions simultanées max'),
        ('cour_supreme.session.secure_cookies', 'true', 'boolean', 'Cookies sécurisés'),
        
        # Mots de passe
        ('cour_supreme.password.min_length', '12', 'integer', 'Longueur minimale mot de passe'),
        ('cour_supreme.password.complexity', 'true', 'boolean', 'Complexité requise'),
        ('cour_supreme.password.history', '5', 'integer', 'Historique mots de passe'),
        ('cour_supreme.password.expiry_days', '90', 'integer', 'Expiration mot de passe (jours)'),
        
        # API
        ('cour_supreme.api.rate_limit', '1000', 'integer', 'Limite requêtes API/heure'),
        ('cour_supreme.api.token_expiry', '3600', 'integer', 'Expiration token API (secondes)'),
        ('cour_supreme.api.cors_enabled', 'false', 'boolean', 'CORS activé'),
        
        # Surveillance
        ('cour_supreme.monitoring.failed_login_threshold', '5', 'integer', 'Seuil tentatives échouées'),
        ('cour_supreme.monitoring.lockout_duration', '1800', 'integer', 'Durée verrouillage (secondes)'),
        ('cour_supreme.monitoring.suspicious_activity', 'true', 'boolean', 'Détection activité suspecte'),
        
        # Chiffrement
        ('cour_supreme.encryption.algorithm', 'AES-256-GCM', 'string', 'Algorithme de chiffrement'),
        ('cour_supreme.encryption.key_rotation_days', '365', 'integer', 'Rotation clés (jours)'),
        ('cour_supreme.encryption.backup_encrypted', 'true', 'boolean', 'Sauvegardes chiffrées'),
    ]
    
    for key, value, param_type, description in security_params:
        Config.set_param(key, value, param_type, description, 'cour_supreme_security')
    
    _logger.info("Paramètres de sécurité configurés")


def _initialize_redis_cache(env):
    """Initialise le cache Redis pour la sécurité"""
    _logger.info("Initialisation du cache Redis...")
    
    try:
        import redis
        
        # Configuration Redis pour la sécurité
        redis_client = redis.Redis(
            host='localhost',
            port=6379,
            db=2,  # Base dédiée à la sécurité
            decode_responses=True
        )
        
        # Test de connexion
        redis_client.ping()
        
        # Configuration des espaces de noms
        namespaces = [
            'cour_supreme:sessions',
            'cour_supreme:mfa_tokens',
            'cour_supreme:api_tokens',
            'cour_supreme:failed_logins',
            'cour_supreme:rate_limits'
        ]
        
        for namespace in namespaces:
            redis_client.set(f"{namespace}:initialized", "true", ex=3600)
        
        _logger.info("Cache Redis initialisé avec succès")
        
    except Exception as e:
        _logger.warning(f"Impossible d'initialiser Redis: {e}")


def _configure_security_policies(env):
    """Configure les politiques de sécurité"""
    _logger.info("Configuration des politiques de sécurité...")
    
    # Créer les enregistrements de politique de sécurité
    SecurityPolicy = env['cour.supreme.security.policy']
    
    policies = [
        {
            'name': 'Politique de Mot de Passe',
            'type': 'password',
            'description': 'Règles de complexité des mots de passe',
            'rules': {
                'min_length': 12,
                'require_uppercase': True,
                'require_lowercase': True,
                'require_numbers': True,
                'require_symbols': True,
                'forbidden_patterns': ['123456', 'password', 'admin'],
                'history_check': 5
            },
            'active': True
        },
        {
            'name': 'Politique de Session',
            'type': 'session',
            'description': 'Gestion des sessions utilisateur',
            'rules': {
                'timeout': 28800,  # 8 heures
                'max_concurrent': 3,
                'secure_cookies': True,
                'ip_validation': True,
                'user_agent_validation': True
            },
            'active': True
        },
        {
            'name': 'Politique API',
            'type': 'api',
            'description': 'Sécurité des API REST',
            'rules': {
                'rate_limit': 1000,  # par heure
                'token_expiry': 3600,  # 1 heure
                'require_https': True,
                'cors_enabled': False,
                'allowed_origins': []
            },
            'active': True
        },
        {
            'name': 'Politique de Surveillance',
            'type': 'monitoring',
            'description': 'Surveillance et détection d\'intrusion',
            'rules': {
                'failed_login_threshold': 5,
                'lockout_duration': 1800,  # 30 minutes
                'suspicious_activity_detection': True,
                'geo_blocking': False,
                'time_based_access': False
            },
            'active': True
        }
    ]
    
    for policy_data in policies:
        existing = SecurityPolicy.search([('name', '=', policy_data['name'])])
        if not existing:
            SecurityPolicy.create(policy_data)
    
    _logger.info("Politiques de sécurité configurées")