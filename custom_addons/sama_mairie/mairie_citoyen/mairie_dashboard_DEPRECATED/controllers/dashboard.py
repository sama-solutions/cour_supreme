# -*- coding: utf-8 -*-

from odoo import http
from odoo.http import request

class MairieMenu(http.Controller):
    """Menu interne (navigation moderne 3 niveaux).
    Attention: la landing page publique/interne est gérée par le module principal
    (controllers/landing.py). Ici, nous ne servons PAS /mairie/landing.
    """

    # Point d'entrée du MENU interne (backend/web)
    @http.route('/mairie/menu', type='http', auth='user', sitemap=False)
    def mairie_menu(self, **kw):
        return request.render('mairie_dashboard.main_dashboard_template', {})

    # Compatibilité ancienne URL
    @http.route('/mairie/dashboard', type='http', auth='user')
    def main_menu_old(self, **kw):
        return request.redirect('/mairie/menu')

    # ================================
    # NIVEAU 2 - COMPÉTENCES
    # ================================

    @http.route('/mairie/menu/competences-municipales', type='http', auth='user')
    def competences_municipales(self, **kw):
        return request.render('mairie_dashboard.competences_municipales_template', {})

    @http.route('/mairie/menu/competences-transferees', type='http', auth='user')
    def competences_transferees(self, **kw):
        return request.render('mairie_dashboard.competences_transferees_template', {})

    # Aliases de compatibilité depuis /mairie/landing/* vers /mairie/menu/*
    @http.route('/mairie/landing/competences-municipales', type='http', auth='user')
    def competences_municipales_alias(self, **kw):
        return request.redirect('/mairie/menu/competences-municipales')

    @http.route('/mairie/landing/competences-transferees', type='http', auth='user')
    def competences_transferees_alias(self, **kw):
        return request.redirect('/mairie/menu/competences-transferees')

    # ================================
    # NIVEAU 3 - MUNICIPALES
    # ================================

    @http.route('/mairie/menu/etat-civil', type='http', auth='user')
    def etat_civil_submenu(self, **kw):
        return request.render('mairie_dashboard.etat_civil_dashboard_template', {})

    @http.route('/mairie/menu/police-securite', type='http', auth='user')
    def police_securite_submenu(self, **kw):
        return request.render('mairie_dashboard.police_securite_dashboard_template', {})

    @http.route('/mairie/menu/services-citoyens', type='http', auth='user')
    def services_citoyens_submenu(self, **kw):
        return request.render('mairie_dashboard.services_citoyens_dashboard_template', {})

    @http.route('/mairie/menu/gestion-interne', type='http', auth='user')
    def gestion_interne_submenu(self, **kw):
        return request.render('mairie_dashboard.gestion_interne_dashboard_template', {})

    # Aliases depuis /mairie/landing/*
    @http.route('/mairie/landing/etat-civil', type='http', auth='user')
    def etat_civil_submenu_alias(self, **kw):
        return request.redirect('/mairie/menu/etat-civil')

    @http.route('/mairie/landing/police-securite', type='http', auth='user')
    def police_securite_submenu_alias(self, **kw):
        return request.redirect('/mairie/menu/police-securite')

    @http.route('/mairie/landing/services-citoyens', type='http', auth='user')
    def services_citoyens_submenu_alias(self, **kw):
        return request.redirect('/mairie/menu/services-citoyens')

    @http.route('/mairie/landing/gestion-interne', type='http', auth='user')
    def gestion_interne_submenu_alias(self, **kw):
        return request.redirect('/mairie/menu/gestion-interne')

    # ================================
    # NIVEAU 3 - TRANSFÉRÉES (9)
    # ================================

    @http.route('/mairie/menu/urbanisme', type='http', auth='user')
    def urbanisme_submenu(self, **kw):
        return request.render('mairie_dashboard.urbanisme_dashboard_template', {})

    @http.route('/mairie/menu/environnement', type='http', auth='user')
    def environnement_submenu(self, **kw):
        return request.render('mairie_dashboard.environnement_dashboard_template', {})

    @http.route('/mairie/menu/sante-social', type='http', auth='user')
    def sante_social_submenu(self, **kw):
        return request.render('mairie_dashboard.sante_social_dashboard_template', {})

    @http.route('/mairie/menu/education-culture', type='http', auth='user')
    def education_culture_submenu(self, **kw):
        return request.render('mairie_dashboard.education_culture_dashboard_template', {})

    @http.route('/mairie/menu/dev-economique', type='http', auth='user')
    def dev_economique_submenu(self, **kw):
        return request.render('mairie_dashboard.dev_economique_dashboard_template', {})

    @http.route('/mairie/menu/domaines-forets', type='http', auth='user')
    def domaines_forets_submenu(self, **kw):
        return request.render('mairie_dashboard.domaines_forets_dashboard_template', {})

    @http.route('/mairie/menu/protection-civile', type='http', auth='user')
    def protection_civile_submenu(self, **kw):
        return request.render('mairie_dashboard.protection_civile_dashboard_template', {})

    @http.route('/mairie/menu/assainissement', type='http', auth='user')
    def assainissement_submenu(self, **kw):
        return request.render('mairie_dashboard.assainissement_dashboard_template', {})

    @http.route('/mairie/menu/equipements', type='http', auth='user')
    def equipements_submenu(self, **kw):
        return request.render('mairie_dashboard.equipements_dashboard_template', {})

    # Aliases depuis /mairie/landing/*
    @http.route('/mairie/landing/urbanisme', type='http', auth='user')
    def urbanisme_submenu_alias(self, **kw):
        return request.redirect('/mairie/menu/urbanisme')

    @http.route('/mairie/landing/environnement', type='http', auth='user')
    def environnement_submenu_alias(self, **kw):
        return request.redirect('/mairie/menu/environnement')

    @http.route('/mairie/landing/sante-social', type='http', auth='user')
    def sante_social_submenu_alias(self, **kw):
        return request.redirect('/mairie/menu/sante-social')

    @http.route('/mairie/landing/education-culture', type='http', auth='user')
    def education_culture_submenu_alias(self, **kw):
        return request.redirect('/mairie/menu/education-culture')

    @http.route('/mairie/landing/dev-economique', type='http', auth='user')
    def dev_economique_submenu_alias(self, **kw):
        return request.redirect('/mairie/menu/dev-economique')

    @http.route('/mairie/landing/domaines-forets', type='http', auth='user')
    def domaines_forets_submenu_alias(self, **kw):
        return request.redirect('/mairie/menu/domaines-forets')

    @http.route('/mairie/landing/protection-civile', type='http', auth='user')
    def protection_civile_submenu_alias(self, **kw):
        return request.redirect('/mairie/menu/protection-civile')

    @http.route('/mairie/landing/assainissement', type='http', auth='user')
    def assainissement_submenu_alias(self, **kw):
        return request.redirect('/mairie/menu/assainissement')

    @http.route('/mairie/landing/equipements', type='http', auth='user')
    def equipements_submenu_alias(self, **kw):
        return request.redirect('/mairie/menu/equipements')
