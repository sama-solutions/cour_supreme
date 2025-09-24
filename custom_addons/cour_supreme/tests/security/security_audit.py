# -*- coding: utf-8 -*-

"""
Tests de sécurité avancés pour le module Cour Suprême du Sénégal
Audit de sécurité automatisé avec vérifications OWASP
"""

import requests
import json
import time
import hashlib
import base64
import jwt
from datetime import datetime, timedelta
import logging

# Configuration du logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SecurityAudit:
    """Classe principale pour l'audit de sécurité"""
    
    def __init__(self, base_url="http://localhost:8069"):
        self.base_url = base_url
        self.session = requests.Session()
        self.vulnerabilities = []
        self.passed_tests = []
        
    def log_vulnerability(self, test_name, severity, description, details=None):
        """Enregistrer une vulnérabilité détectée"""
        vuln = {
            'test': test_name,
            'severity': severity,
            'description': description,
            'details': details or {},
            'timestamp': datetime.now().isoformat()
        }
        self.vulnerabilities.append(vuln)
        logger.warning(f"VULNÉRABILITÉ {severity}: {test_name} - {description}")
    
    def log_passed_test(self, test_name, description):
        """Enregistrer un test réussi"""
        test = {
            'test': test_name,
            'description': description,
            'timestamp': datetime.now().isoformat()
        }
        self.passed_tests.append(test)
        logger.info(f"TEST RÉUSSI: {test_name} - {description}")
    
    def test_sql_injection(self):
        """Test d'injection SQL"""
        logger.info("=== Test d'injection SQL ===")
        
        # Payloads d'injection SQL communes
        sql_payloads = [
            "' OR '1'='1",
            "'; DROP TABLE res_users; --",
            "' UNION SELECT * FROM res_users --",
            "admin'--",
            "admin' OR 1=1#"
        ]
        
        # Test sur l'endpoint de login
        for payload in sql_payloads:
            try:
                response = self.session.post(f"{self.base_url}/web/login", data={
                    'login': payload,
                    'password': 'test'
                })
                
                # Vérifier si l'injection a réussi
                if response.status_code == 200 and 'error' not in response.text.lower():
                    if 'dashboard' in response.text.lower() or 'menu' in response.text.lower():
                        self.log_vulnerability(
                            "SQL Injection",
                            "CRITIQUE",
                            f"Injection SQL possible avec payload: {payload}",
                            {'payload': payload, 'response_code': response.status_code}
                        )
                        return
                        
            except Exception as e:
                logger.error(f"Erreur lors du test SQL injection: {e}")
        
        self.log_passed_test("SQL Injection", "Aucune injection SQL détectée")
    
    def test_xss_vulnerabilities(self):
        """Test de vulnérabilités XSS"""
        logger.info("=== Test de vulnérabilités XSS ===")
        
        # Payloads XSS communes
        xss_payloads = [
            "<script>alert('XSS')</script>",
            "javascript:alert('XSS')",
            "<img src=x onerror=alert('XSS')>",
            "';alert('XSS');//",
            "<svg onload=alert('XSS')>"
        ]
        
        # Test sur différents endpoints
        test_endpoints = [
            "/web/login",
            "/api/v1/specialites",
            "/web/search"
        ]
        
        xss_found = False
        for endpoint in test_endpoints:
            for payload in xss_payloads:
                try:
                    # Test GET avec payload dans l'URL
                    response = self.session.get(f"{self.base_url}{endpoint}?search={payload}")
                    
                    if payload in response.text and 'text/html' in response.headers.get('content-type', ''):
                        self.log_vulnerability(
                            "XSS Vulnerability",
                            "ÉLEVÉE",
                            f"XSS possible sur {endpoint} avec payload: {payload}",
                            {'endpoint': endpoint, 'payload': payload}
                        )
                        xss_found = True
                        
                except Exception as e:
                    logger.error(f"Erreur lors du test XSS: {e}")
        
        if not xss_found:
            self.log_passed_test("XSS Protection", "Aucune vulnérabilité XSS détectée")
    
    def test_csrf_protection(self):
        """Test de protection CSRF"""
        logger.info("=== Test de protection CSRF ===")
        
        try:
            # Tenter une action sensible sans token CSRF
            response = self.session.post(f"{self.base_url}/web/dataset/call_kw", 
                                       json={
                                           'model': 'res.users',
                                           'method': 'create',
                                           'args': [{'name': 'CSRF Test User', 'login': 'csrf_test'}]
                                       })
            
            if response.status_code == 200:
                data = response.json()
                if 'error' not in data:
                    self.log_vulnerability(
                        "CSRF Protection",
                        "MOYENNE",
                        "Protection CSRF insuffisante détectée",
                        {'response': data}
                    )
                    return
                    
        except Exception as e:
            logger.error(f"Erreur lors du test CSRF: {e}")
        
        self.log_passed_test("CSRF Protection", "Protection CSRF active")
    
    def test_authentication_bypass(self):
        """Test de contournement d'authentification"""
        logger.info("=== Test de contournement d'authentification ===")
        
        # Test d'accès direct aux ressources protégées
        protected_endpoints = [
            "/web/database/manager",
            "/web/database/create",
            "/web/database/duplicate",
            "/web/database/drop"
        ]
        
        bypass_found = False
        for endpoint in protected_endpoints:
            try:
                response = self.session.get(f"{self.base_url}{endpoint}")
                
                if response.status_code == 200 and 'login' not in response.text.lower():
                    self.log_vulnerability(
                        "Authentication Bypass",
                        "CRITIQUE",
                        f"Accès non autorisé possible à {endpoint}",
                        {'endpoint': endpoint, 'status_code': response.status_code}
                    )
                    bypass_found = True
                    
            except Exception as e:
                logger.error(f"Erreur lors du test d'authentification: {e}")
        
        if not bypass_found:
            self.log_passed_test("Authentication", "Authentification correctement appliquée")
    
    def test_session_security(self):
        """Test de sécurité des sessions"""
        logger.info("=== Test de sécurité des sessions ===")
        
        try:
            # Connexion pour obtenir une session
            login_response = self.session.post(f"{self.base_url}/web/login", data={
                'login': 'admin',
                'password': 'admin'
            })
            
            if login_response.status_code == 200:
                # Vérifier les cookies de session
                cookies = self.session.cookies
                session_cookie = None
                
                for cookie in cookies:
                    if 'session' in cookie.name.lower():
                        session_cookie = cookie
                        break
                
                if session_cookie:
                    # Vérifier les attributs de sécurité du cookie
                    issues = []
                    
                    if not session_cookie.secure:
                        issues.append("Cookie non sécurisé (manque Secure flag)")
                    
                    if not hasattr(session_cookie, 'httponly') or not session_cookie.httponly:
                        issues.append("Cookie accessible via JavaScript (manque HttpOnly)")
                    
                    if issues:
                        self.log_vulnerability(
                            "Session Security",
                            "MOYENNE",
                            "Problèmes de sécurité des cookies de session",
                            {'issues': issues}
                        )
                    else:
                        self.log_passed_test("Session Security", "Cookies de session sécurisés")
                        
        except Exception as e:
            logger.error(f"Erreur lors du test de session: {e}")
    
    def test_api_security(self):
        """Test de sécurité de l'API"""
        logger.info("=== Test de sécurité de l'API ===")
        
        # Test d'accès API sans authentification
        api_endpoints = [
            "/api/v1/specialites",
            "/api/v1/formations",
            "/api/v1/users/profile",
            "/api/v1/audit/logs"
        ]
        
        unauthorized_access = False
        for endpoint in api_endpoints:
            try:
                response = requests.get(f"{self.base_url}{endpoint}")
                
                if response.status_code == 200:
                    self.log_vulnerability(
                        "API Security",
                        "ÉLEVÉE",
                        f"Accès API non autorisé possible à {endpoint}",
                        {'endpoint': endpoint}
                    )
                    unauthorized_access = True
                    
            except Exception as e:
                logger.error(f"Erreur lors du test API: {e}")
        
        if not unauthorized_access:
            self.log_passed_test("API Security", "API correctement protégée")
        
        # Test de rate limiting
        self.test_rate_limiting()
    
    def test_rate_limiting(self):
        """Test de limitation de débit"""
        logger.info("=== Test de limitation de débit ===")
        
        try:
            # Effectuer de nombreuses requêtes rapidement
            rapid_requests = 0
            for i in range(50):
                response = requests.get(f"{self.base_url}/api/v1/health")
                if response.status_code == 200:
                    rapid_requests += 1
                elif response.status_code == 429:  # Too Many Requests
                    self.log_passed_test("Rate Limiting", "Limitation de débit active")
                    return
                time.sleep(0.1)
            
            if rapid_requests >= 45:  # Si presque toutes les requêtes passent
                self.log_vulnerability(
                    "Rate Limiting",
                    "MOYENNE",
                    "Limitation de débit insuffisante ou absente",
                    {'successful_requests': rapid_requests}
                )
            else:
                self.log_passed_test("Rate Limiting", "Limitation de débit détectée")
                
        except Exception as e:
            logger.error(f"Erreur lors du test de rate limiting: {e}")
    
    def test_information_disclosure(self):
        """Test de divulgation d'informations"""
        logger.info("=== Test de divulgation d'informations ===")
        
        # Test d'endpoints qui pourraient révéler des informations sensibles
        info_endpoints = [
            "/web/database/list",
            "/web/version",
            "/web/static/src/js/boot.js",
            "/.git/config",
            "/robots.txt",
            "/sitemap.xml"
        ]
        
        info_disclosed = False
        for endpoint in info_endpoints:
            try:
                response = requests.get(f"{self.base_url}{endpoint}")
                
                if response.status_code == 200:
                    # Vérifier si des informations sensibles sont exposées
                    sensitive_patterns = [
                        'password',
                        'secret',
                        'key',
                        'token',
                        'database',
                        'version'
                    ]
                    
                    content = response.text.lower()
                    for pattern in sensitive_patterns:
                        if pattern in content:
                            self.log_vulnerability(
                                "Information Disclosure",
                                "FAIBLE",
                                f"Informations potentiellement sensibles exposées sur {endpoint}",
                                {'endpoint': endpoint, 'pattern': pattern}
                            )
                            info_disclosed = True
                            break
                            
            except Exception as e:
                logger.error(f"Erreur lors du test de divulgation: {e}")
        
        if not info_disclosed:
            self.log_passed_test("Information Disclosure", "Aucune divulgation d'information détectée")
    
    def test_encryption_strength(self):
        """Test de la force du chiffrement"""
        logger.info("=== Test de la force du chiffrement ===")
        
        try:
            # Vérifier les en-têtes de sécurité
            response = requests.get(f"{self.base_url}/web")
            headers = response.headers
            
            security_headers = {
                'Strict-Transport-Security': 'HSTS manquant',
                'X-Content-Type-Options': 'Protection MIME manquante',
                'X-Frame-Options': 'Protection clickjacking manquante',
                'X-XSS-Protection': 'Protection XSS manquante',
                'Content-Security-Policy': 'CSP manquante'
            }
            
            missing_headers = []
            for header, description in security_headers.items():
                if header not in headers:
                    missing_headers.append(description)
            
            if missing_headers:
                self.log_vulnerability(
                    "Security Headers",
                    "MOYENNE",
                    "En-têtes de sécurité manquants",
                    {'missing_headers': missing_headers}
                )
            else:
                self.log_passed_test("Security Headers", "Tous les en-têtes de sécurité présents")
                
        except Exception as e:
            logger.error(f"Erreur lors du test de chiffrement: {e}")
    
    def generate_report(self):
        """Générer le rapport d'audit de sécurité"""
        logger.info("=== Génération du rapport d'audit ===")
        
        report = {
            'audit_date': datetime.now().isoformat(),
            'target': self.base_url,
            'summary': {
                'total_tests': len(self.passed_tests) + len(self.vulnerabilities),
                'passed_tests': len(self.passed_tests),
                'vulnerabilities_found': len(self.vulnerabilities),
                'critical_vulnerabilities': len([v for v in self.vulnerabilities if v['severity'] == 'CRITIQUE']),
                'high_vulnerabilities': len([v for v in self.vulnerabilities if v['severity'] == 'ÉLEVÉE']),
                'medium_vulnerabilities': len([v for v in self.vulnerabilities if v['severity'] == 'MOYENNE']),
                'low_vulnerabilities': len([v for v in self.vulnerabilities if v['severity'] == 'FAIBLE'])
            },
            'vulnerabilities': self.vulnerabilities,
            'passed_tests': self.passed_tests
        }
        
        # Sauvegarder le rapport
        report_filename = f"security_audit_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_filename, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Rapport d'audit sauvegardé: {report_filename}")
        
        # Afficher le résumé
        print("\n" + "="*60)
        print("RAPPORT D'AUDIT DE SÉCURITÉ - COUR SUPRÊME DU SÉNÉGAL")
        print("="*60)
        print(f"Date: {report['audit_date']}")
        print(f"Cible: {report['target']}")
        print(f"Tests total: {report['summary']['total_tests']}")
        print(f"Tests réussis: {report['summary']['passed_tests']}")
        print(f"Vulnérabilités trouvées: {report['summary']['vulnerabilities_found']}")
        print(f"  - Critiques: {report['summary']['critical_vulnerabilities']}")
        print(f"  - Élevées: {report['summary']['high_vulnerabilities']}")
        print(f"  - Moyennes: {report['summary']['medium_vulnerabilities']}")
        print(f"  - Faibles: {report['summary']['low_vulnerabilities']}")
        print("="*60)
        
        return report
    
    def run_full_audit(self):
        """Exécuter l'audit complet de sécurité"""
        logger.info("DÉBUT DE L'AUDIT DE SÉCURITÉ COMPLET")
        
        # Exécuter tous les tests
        self.test_sql_injection()
        self.test_xss_vulnerabilities()
        self.test_csrf_protection()
        self.test_authentication_bypass()
        self.test_session_security()
        self.test_api_security()
        self.test_information_disclosure()
        self.test_encryption_strength()
        
        # Générer le rapport
        return self.generate_report()


if __name__ == "__main__":
    # Exécution de l'audit
    audit = SecurityAudit()
    report = audit.run_full_audit()
    
    # Code de sortie basé sur les vulnérabilités critiques
    critical_vulns = report['summary']['critical_vulnerabilities']
    exit(1 if critical_vulns > 0 else 0)