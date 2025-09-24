/* JavaScript pour le Dashboard de la Cour Suprême */

odoo.define('cour_supreme_base.dashboard', function (require) {
    'use strict';

    var core = require('web.core');
    var Widget = require('web.Widget');
    var rpc = require('web.rpc');
    var session = require('web.session');

    var _t = core._t;

    /**
     * Widget Dashboard principal de la Cour Suprême
     */
    var CourSupremeDashboard = Widget.extend({
        template: 'CourSupremeDashboard',
        
        events: {
            'click .o_dashboard_action': '_onDashboardAction',
            'click .o_refresh_dashboard': '_onRefreshDashboard',
        },

        /**
         * Initialisation du dashboard
         */
        init: function (parent, options) {
            this._super.apply(this, arguments);
            this.options = options || {};
            this.data = {};
        },

        /**
         * Démarrage du widget
         */
        start: function () {
            var self = this;
            return this._super().then(function () {
                return self._loadDashboardData();
            });
        },

        /**
         * Chargement des données du dashboard
         */
        _loadDashboardData: function () {
            var self = this;
            return rpc.query({
                model: 'cour.supreme.config',
                method: 'get_dashboard_data',
                args: [],
            }).then(function (data) {
                self.data = data;
                self._updateDashboard();
            }).catch(function (error) {
                console.error('Erreur lors du chargement des données du dashboard:', error);
                self._showError(_t('Erreur lors du chargement des données'));
            });
        },

        /**
         * Mise à jour de l'affichage du dashboard
         */
        _updateDashboard: function () {
            var self = this;
            
            // Mise à jour des statistiques
            this._updateStatistics();
            
            // Mise à jour des informations système
            this._updateSystemInfo();
            
            // Mise à jour de la sécurité
            this._updateSecurityInfo();
            
            // Animation d'apparition
            this.$el.addClass('o_cour_supreme_fade_in');
        },

        /**
         * Mise à jour des statistiques
         */
        _updateStatistics: function () {
            var data = this.data;
            
            // Nombre de formations
            this.$('#nb_formations').text(data.nb_formations || 0);
            
            // Nombre de magistrats
            this.$('#nb_magistrats').text(data.nb_magistrats || 0);
            
            // Nombre de spécialités
            this.$('#nb_specialites').text(data.nb_specialites || 0);
            
            // Nombre d'utilisateurs
            this.$('#nb_utilisateurs').text(data.nb_utilisateurs || 0);
        },

        /**
         * Mise à jour des informations système
         */
        _updateSystemInfo: function () {
            var data = this.data;
            
            // Version du système
            this.$('#system_version').text(data.system_version || '1.0.0');
            
            // Dernière mise à jour
            if (data.last_update) {
                var lastUpdate = moment(data.last_update).format('DD/MM/YYYY HH:mm');
                this.$('#last_update').text(lastUpdate);
            }
        },

        /**
         * Mise à jour des informations de sécurité
         */
        _updateSecurityInfo: function () {
            var data = this.data;
            
            // Dernière connexion
            if (data.last_login) {
                var lastLogin = moment(data.last_login).format('DD/MM/YYYY HH:mm');
                this.$('#last_login').text(lastLogin);
            }
        },

        /**
         * Gestion des actions du dashboard
         */
        _onDashboardAction: function (event) {
            event.preventDefault();
            var $target = $(event.currentTarget);
            var action = $target.data('action');
            
            switch (action) {
                case 'formations':
                    this._openFormations();
                    break;
                case 'magistrats':
                    this._openMagistrats();
                    break;
                case 'specialites':
                    this._openSpecialites();
                    break;
                case 'utilisateurs':
                    this._openUtilisateurs();
                    break;
                case 'configuration':
                    this._openConfiguration();
                    break;
                case 'audit':
                    this._openAuditLog();
                    break;
                case 'documentation':
                    this._openDocumentation();
                    break;
                case 'support':
                    this._openSupport();
                    break;
                default:
                    console.warn('Action non reconnue:', action);
            }
        },

        /**
         * Rafraîchissement du dashboard
         */
        _onRefreshDashboard: function (event) {
            event.preventDefault();
            this._loadDashboardData();
        },

        /**
         * Ouverture de la vue Formations
         */
        _openFormations: function () {
            this.do_action({
                type: 'ir.actions.act_window',
                name: _t('Formations de Jugement'),
                res_model: 'cour.supreme.formation',
                view_mode: 'kanban,tree,form',
                target: 'current',
            });
        },

        /**
         * Ouverture de la vue Magistrats
         */
        _openMagistrats: function () {
            this.do_action({
                type: 'ir.actions.act_window',
                name: _t('Magistrats'),
                res_model: 'res.users',
                view_mode: 'kanban,tree,form',
                domain: [['grade', 'in', ['conseiller', 'president_chambre', 'premier_president']]],
                target: 'current',
            });
        },

        /**
         * Ouverture de la vue Spécialités
         */
        _openSpecialites: function () {
            this.do_action({
                type: 'ir.actions.act_window',
                name: _t('Spécialités Juridiques'),
                res_model: 'cour.supreme.specialite',
                view_mode: 'kanban,tree,form',
                target: 'current',
            });
        },

        /**
         * Ouverture de la vue Utilisateurs
         */
        _openUtilisateurs: function () {
            this.do_action({
                type: 'ir.actions.act_window',
                name: _t('Utilisateurs'),
                res_model: 'res.users',
                view_mode: 'tree,form',
                target: 'current',
            });
        },

        /**
         * Ouverture de la configuration
         */
        _openConfiguration: function () {
            this.do_action({
                type: 'ir.actions.act_window',
                name: _t('Configuration'),
                res_model: 'cour.supreme.config',
                view_mode: 'tree,form',
                target: 'current',
            });
        },

        /**
         * Ouverture du journal d'audit
         */
        _openAuditLog: function () {
            this.do_action({
                type: 'ir.actions.act_window',
                name: _t('Journal d\'Audit'),
                res_model: 'cour.supreme.audit.log',
                view_mode: 'tree,form',
                target: 'current',
            });
        },

        /**
         * Ouverture de la documentation
         */
        _openDocumentation: function () {
            window.open('/web/content/cour_supreme_base/static/docs/index.html', '_blank');
        },

        /**
         * Ouverture du support
         */
        _openSupport: function () {
            this.do_action({
                type: 'ir.actions.act_url',
                url: 'mailto:support@cour-supreme.sn?subject=Support Technique',
                target: 'new',
            });
        },

        /**
         * Affichage d'une erreur
         */
        _showError: function (message) {
            this.displayNotification({
                title: _t('Erreur'),
                message: message,
                type: 'danger',
            });
        },

        /**
         * Affichage d'un succès
         */
        _showSuccess: function (message) {
            this.displayNotification({
                title: _t('Succès'),
                message: message,
                type: 'success',
            });
        },
    });

    /**
     * Fonctions globales pour les boutons du dashboard
     */
    window.openFormations = function () {
        var action = {
            type: 'ir.actions.act_window',
            name: _t('Formations de Jugement'),
            res_model: 'cour.supreme.formation',
            view_mode: 'kanban,tree,form',
            target: 'current',
        };
        odoo.webclient.action_manager.do_action(action);
    };

    window.openMagistrats = function () {
        var action = {
            type: 'ir.actions.act_window',
            name: _t('Magistrats'),
            res_model: 'res.users',
            view_mode: 'kanban,tree,form',
            domain: [['grade', 'in', ['conseiller', 'president_chambre', 'premier_president']]],
            target: 'current',
        };
        odoo.webclient.action_manager.do_action(action);
    };

    window.openSpecialites = function () {
        var action = {
            type: 'ir.actions.act_window',
            name: _t('Spécialités Juridiques'),
            res_model: 'cour.supreme.specialite',
            view_mode: 'kanban,tree,form',
            target: 'current',
        };
        odoo.webclient.action_manager.do_action(action);
    };

    window.openUtilisateurs = function () {
        var action = {
            type: 'ir.actions.act_window',
            name: _t('Utilisateurs'),
            res_model: 'res.users',
            view_mode: 'tree,form',
            target: 'current',
        };
        odoo.webclient.action_manager.do_action(action);
    };

    window.openConfiguration = function () {
        var action = {
            type: 'ir.actions.act_window',
            name: _t('Configuration'),
            res_model: 'cour.supreme.config',
            view_mode: 'tree,form',
            target: 'current',
        };
        odoo.webclient.action_manager.do_action(action);
    };

    window.openAuditLog = function () {
        var action = {
            type: 'ir.actions.act_window',
            name: _t('Journal d\'Audit'),
            res_model: 'cour.supreme.audit.log',
            view_mode: 'tree,form',
            target: 'current',
        };
        odoo.webclient.action_manager.do_action(action);
    };

    window.openDocumentation = function () {
        window.open('/web/content/cour_supreme_base/static/docs/index.html', '_blank');
    };

    window.openSupport = function () {
        window.open('mailto:support@cour-supreme.sn?subject=Support Technique', '_blank');
    };

    /**
     * Utilitaires pour les statistiques
     */
    var DashboardUtils = {
        /**
         * Formatage des nombres
         */
        formatNumber: function (number) {
            if (number >= 1000000) {
                return (number / 1000000).toFixed(1) + 'M';
            } else if (number >= 1000) {
                return (number / 1000).toFixed(1) + 'K';
            }
            return number.toString();
        },

        /**
         * Calcul de pourcentage
         */
        calculatePercentage: function (value, total) {
            if (total === 0) return 0;
            return Math.round((value / total) * 100);
        },

        /**
         * Formatage des dates
         */
        formatDate: function (date) {
            return moment(date).format('DD/MM/YYYY HH:mm');
        },

        /**
         * Formatage des durées
         */
        formatDuration: function (seconds) {
            var hours = Math.floor(seconds / 3600);
            var minutes = Math.floor((seconds % 3600) / 60);
            
            if (hours > 0) {
                return hours + 'h ' + minutes + 'min';
            } else {
                return minutes + 'min';
            }
        },
    };

    /**
     * Auto-refresh du dashboard
     */
    var DashboardAutoRefresh = {
        interval: null,
        
        start: function (intervalSeconds) {
            var self = this;
            intervalSeconds = intervalSeconds || 300; // 5 minutes par défaut
            
            this.interval = setInterval(function () {
                self.refresh();
            }, intervalSeconds * 1000);
        },
        
        stop: function () {
            if (this.interval) {
                clearInterval(this.interval);
                this.interval = null;
            }
        },
        
        refresh: function () {
            // Rafraîchir les données du dashboard
            if (window.courSupremeDashboard) {
                window.courSupremeDashboard._loadDashboardData();
            }
        },
    };

    // Export des composants
    return {
        CourSupremeDashboard: CourSupremeDashboard,
        DashboardUtils: DashboardUtils,
        DashboardAutoRefresh: DashboardAutoRefresh,
    };
});

// Initialisation au chargement de la page
$(document).ready(function () {
    // Démarrage de l'auto-refresh si configuré
    var autoRefreshInterval = 300; // 5 minutes
    if (autoRefreshInterval > 0) {
        odoo.define('cour_supreme_base.dashboard').DashboardAutoRefresh.start(autoRefreshInterval);
    }
});