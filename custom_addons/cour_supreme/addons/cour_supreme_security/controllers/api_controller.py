# -*- coding: utf-8 -*-

import json
import jwt
import logging
from datetime import datetime, timedelta
from functools import wraps

from odoo import http, _
from odoo.http import request
from odoo.exceptions import AccessError, ValidationError

_logger = logging.getLogger(__name__)


def api_auth_required(f):
    """Décorateur pour l'authentification API"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Vérifier le token d'authentification
        auth_header = request.httprequest.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return {'error': 'Token d\'authentification requis', 'code': 401}
        
        token = auth_header.split(' ')[1]
        
        try:
            # Vérifier et décoder le token JWT
            Config = request.env['cour.supreme.config']
            secret_key = Config.get_param('cour_supreme.jwt.secret_key')
            
            payload = jwt.decode(token, secret_key, algorithms=['HS256'])
            
            # Vérifier l'expiration
            if datetime.utcnow().timestamp() > payload.get('exp', 0):
                return {'error': 'Token expiré', 'code': 401}
            
            # Récupérer l'utilisateur
            user_id = payload.get('user_id')
            user = request.env['res.users'].sudo().browse(user_id)
            
            if not user.exists() or not user.active:
                return {'error': 'Utilisateur invalide', 'code': 401}
            
            # Mettre l'utilisateur dans le contexte
            request.api_user = user
            
        except jwt.InvalidTokenError:
            return {'error': 'Token invalide', 'code': 401}
        except Exception as e:
            _logger.error(f"Erreur d'authentification API: {e}")
            return {'error': 'Erreur d\'authentification', 'code': 500}
        
        return f(*args, **kwargs)
    
    return decorated_function


def rate_limit(max_requests=100, window=3600):
    """Décorateur pour la limitation de débit"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            try:
                import redis
                
                # Connexion Redis
                redis_client = redis.Redis(host='localhost', port=6379, db=2)
                
                # Clé pour le rate limiting
                client_ip = request.httprequest.environ.get('REMOTE_ADDR')
                user_id = getattr(request, 'api_user', None)
                
                if user_id:
                    key = f"rate_limit:user:{user_id.id}"
                else:
                    key = f"rate_limit:ip:{client_ip}"
                
                # Vérifier le nombre de requêtes
                current_requests = redis_client.get(key)
                
                if current_requests is None:
                    # Première requête dans la fenêtre
                    redis_client.setex(key, window, 1)
                else:
                    current_requests = int(current_requests)
                    if current_requests >= max_requests:
                        return {
                            'error': 'Limite de débit dépassée',
                            'code': 429,
                            'retry_after': redis_client.ttl(key)
                        }
                    
                    # Incrémenter le compteur
                    redis_client.incr(key)
                
            except Exception as e:
                _logger.warning(f"Erreur rate limiting: {e}")
                # Continuer sans rate limiting en cas d'erreur Redis
            
            return f(*args, **kwargs)
        
        return decorated_function
    return decorator


class CourSupremeAPIController(http.Controller):
    """Contrôleur API REST pour la Cour Suprême"""

    @http.route('/api/v1/auth/login', type='json', auth='none', methods=['POST'], csrf=False)
    def api_login(self, **kwargs):
        """Authentification API avec génération de token JWT"""
        try:
            data = request.jsonrequest
            login = data.get('login')
            password = data.get('password')
            mfa_code = data.get('mfa_code')
            
            if not login or not password:
                return {'error': 'Login et mot de passe requis', 'code': 400}
            
            # Authentification de base
            uid = request.session.authenticate(request.session.db, login, password)
            if not uid:
                return {'error': 'Identifiants invalides', 'code': 401}
            
            user = request.env['res.users'].sudo().browse(uid)
            
            # Vérifier si le MFA est requis
            MFAToken = request.env['cour.supreme.mfa.token']
            if MFAToken.is_mfa_required(user):
                if not mfa_code:
                    return {
                        'error': 'Code MFA requis',
                        'code': 402,  # Code personnalisé pour MFA requis
                        'mfa_required': True
                    }
                
                # Vérifier le code MFA
                mfa_token = MFAToken.search([('user_id', '=', uid), ('active', '=', True)], limit=1)
                if not mfa_token or not mfa_token.verify_token(mfa_code):
                    return {'error': 'Code MFA invalide', 'code': 401}
            
            # Générer le token JWT
            token = self._generate_jwt_token(user)
            
            # Log de sécurité
            request.env['cour.supreme.audit.log'].sudo().log_security_event(
                f"Connexion API réussie pour {user.name}",
                details=f"IP: {request.httprequest.environ.get('REMOTE_ADDR')}",
                severity='low'
            )
            
            return {
                'success': True,
                'token': token,
                'user': {
                    'id': user.id,
                    'name': user.name,
                    'email': user.email,
                    'grade': user.grade
                },
                'expires_in': 3600  # 1 heure
            }
            
        except Exception as e:
            _logger.error(f"Erreur lors de l'authentification API: {e}")
            return {'error': 'Erreur interne', 'code': 500}

    def _generate_jwt_token(self, user):
        """Génère un token JWT pour l'utilisateur"""
        Config = request.env['cour.supreme.config']
        secret_key = Config.get_param('cour_supreme.jwt.secret_key')
        token_expiry = Config.get_param('cour_supreme.api.token_expiry', 3600)
        
        payload = {
            'user_id': user.id,
            'login': user.login,
            'grade': user.grade,
            'iat': datetime.utcnow().timestamp(),
            'exp': (datetime.utcnow() + timedelta(seconds=token_expiry)).timestamp()
        }
        
        return jwt.encode(payload, secret_key, algorithm='HS256')

    @http.route('/api/v1/specialites', type='json', auth='none', methods=['GET'], csrf=False)
    @api_auth_required
    @rate_limit(max_requests=100, window=3600)
    def get_specialites(self, **kwargs):
        """Récupère la liste des spécialités"""
        try:
            Specialite = request.env['cour.supreme.specialite']
            
            # Paramètres de filtrage
            params = request.jsonrequest or {}
            chambre = params.get('chambre')
            active_only = params.get('active_only', True)
            
            # Construction du domaine
            domain = []
            if chambre:
                domain.append(('chambre', '=', chambre))
            if active_only:
                domain.append(('active', '=', True))
            
            # Récupération des données
            specialites = Specialite.search(domain)
            
            result = []
            for spec in specialites:
                result.append({
                    'id': spec.id,
                    'name': spec.name,
                    'code': spec.code,
                    'chambre': spec.chambre,
                    'description': spec.description,
                    'nb_formations': spec.nb_formations,
                    'nb_magistrats': spec.nb_magistrats
                })
            
            return {
                'success': True,
                'data': result,
                'count': len(result)
            }
            
        except Exception as e:
            _logger.error(f"Erreur API get_specialites: {e}")
            return {'error': 'Erreur lors de la récupération des spécialités', 'code': 500}

    @http.route('/api/v1/formations', type='json', auth='none', methods=['GET'], csrf=False)
    @api_auth_required
    @rate_limit(max_requests=100, window=3600)
    def get_formations(self, **kwargs):
        """Récupère la liste des formations"""
        try:
            Formation = request.env['cour.supreme.formation']
            
            # Paramètres de filtrage
            params = request.jsonrequest or {}
            chambre = params.get('chambre')
            active_only = params.get('active_only', True)
            
            # Construction du domaine
            domain = []
            if chambre:
                domain.append(('chambre', '=', chambre))
            if active_only:
                domain.append(('active', '=', True))
            
            # Récupération des données
            formations = Formation.search(domain)
            
            result = []
            for formation in formations:
                result.append({
                    'id': formation.id,
                    'name': formation.name,
                    'code': formation.code,
                    'chambre': formation.chambre,
                    'president': {
                        'id': formation.president_id.id,
                        'name': formation.president_id.name
                    } if formation.president_id else None,
                    'nb_magistrats_total': formation.nb_magistrats_total,
                    'nb_magistrats_requis': formation.nb_magistrats_requis,
                    'charge_travail': formation.charge_travail,
                    'specialites': [
                        {
                            'id': spec.id,
                            'name': spec.name,
                            'code': spec.code
                        } for spec in formation.specialite_ids
                    ]
                })
            
            return {
                'success': True,
                'data': result,
                'count': len(result)
            }
            
        except Exception as e:
            _logger.error(f"Erreur API get_formations: {e}")
            return {'error': 'Erreur lors de la récupération des formations', 'code': 500}

    @http.route('/api/v1/users/profile', type='json', auth='none', methods=['GET'], csrf=False)
    @api_auth_required
    @rate_limit(max_requests=50, window=3600)
    def get_user_profile(self, **kwargs):
        """Récupère le profil de l'utilisateur connecté"""
        try:
            user = request.api_user
            
            profile = {
                'id': user.id,
                'name': user.name,
                'email': user.email,
                'login': user.login,
                'grade': user.grade,
                'matricule': user.matricule,
                'bureau': user.bureau,
                'telephone_interne': user.telephone_interne,
                'date_nomination': user.date_nomination.isoformat() if user.date_nomination else None,
                'specialites': [
                    {
                        'id': spec.id,
                        'name': spec.name,
                        'code': spec.code
                    } for spec in user.specialite_ids
                ],
                'formations': [
                    {
                        'id': formation.id,
                        'name': formation.name,
                        'code': formation.code
                    } for formation in user.formation_ids
                ]
            }
            
            return {
                'success': True,
                'data': profile
            }
            
        except Exception as e:
            _logger.error(f"Erreur API get_user_profile: {e}")
            return {'error': 'Erreur lors de la récupération du profil', 'code': 500}

    @http.route('/api/v1/audit/logs', type='json', auth='none', methods=['GET'], csrf=False)
    @api_auth_required
    @rate_limit(max_requests=50, window=3600)
    def get_audit_logs(self, **kwargs):
        """Récupère les logs d'audit (accès restreint)"""
        try:
            user = request.api_user
            
            # Vérifier les permissions
            if not user.has_group('cour_supreme_base.group_cour_supreme_admin'):
                if not user.has_group('cour_supreme_base.group_premier_president'):
                    return {'error': 'Accès non autorisé', 'code': 403}
            
            AuditLog = request.env['cour.supreme.audit.log']
            
            # Paramètres de filtrage
            params = request.jsonrequest or {}
            limit = min(params.get('limit', 50), 100)  # Max 100
            offset = params.get('offset', 0)
            category = params.get('category')
            severity = params.get('severity')
            
            # Construction du domaine
            domain = []
            if category:
                domain.append(('category', '=', category))
            if severity:
                domain.append(('severity', '=', severity))
            
            # Restriction pour le Premier Président
            if user.has_group('cour_supreme_base.group_premier_president') and not user.has_group('cour_supreme_base.group_cour_supreme_admin'):
                domain.append(('category', 'in', ['judicial', 'security']))
            
            # Récupération des données
            logs = AuditLog.search(domain, limit=limit, offset=offset, order='date desc')
            
            result = []
            for log in logs:
                result.append({
                    'id': log.id,
                    'date': log.date.isoformat(),
                    'user': log.user_id.name,
                    'action': log.action,
                    'model': log.model,
                    'operation_type': log.operation_type,
                    'category': log.category,
                    'severity': log.severity,
                    'success': log.success,
                    'ip_address': log.ip_address
                })
            
            return {
                'success': True,
                'data': result,
                'count': len(result),
                'has_more': len(logs) == limit
            }
            
        except Exception as e:
            _logger.error(f"Erreur API get_audit_logs: {e}")
            return {'error': 'Erreur lors de la récupération des logs', 'code': 500}

    @http.route('/api/v1/health', type='json', auth='none', methods=['GET'], csrf=False)
    def health_check(self, **kwargs):
        """Point de contrôle de santé de l'API"""
        try:
            # Vérifier la base de données
            request.env.cr.execute("SELECT 1")
            
            # Vérifier Redis (optionnel)
            redis_status = 'unknown'
            try:
                import redis
                redis_client = redis.Redis(host='localhost', port=6379, db=2)
                redis_client.ping()
                redis_status = 'ok'
            except:
                redis_status = 'error'
            
            return {
                'success': True,
                'status': 'healthy',
                'timestamp': datetime.utcnow().isoformat(),
                'services': {
                    'database': 'ok',
                    'redis': redis_status
                }
            }
            
        except Exception as e:
            _logger.error(f"Erreur health check: {e}")
            return {
                'success': False,
                'status': 'unhealthy',
                'error': str(e)
            }