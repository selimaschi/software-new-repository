from django.contrib import admin
from django.template.response import TemplateResponse
from django.urls import path


class TransConnectAdminSite(admin.AdminSite):
    site_header = 'TransConnect — Espace opérations'
    site_title = 'TransConnect Admin'
    index_title = 'Pilotage des expéditions, des offres et de la flotte'

    def get_urls(self):
        urls = super().get_urls()
        urls_personnalisees = [
            path(
                'health-check/',
                self.admin_view(self.health_check_view),
                name='health-check',
            ),
        ]
        return urls_personnalisees + urls

    def health_check_view(self, request):
        from config.health import controles_integrite

        controles = controles_integrite()
        contexte = {
            **self.each_context(request),
            'title': "Contrôle d'intégrité",
            'controles': controles,
            'total_anomalies': sum(c['nombre'] for c in controles),
        }
        return TemplateResponse(request, 'admin/health_check.html', contexte)