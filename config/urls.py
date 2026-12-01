from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

from EntrepriseApp.views_cbv import InscriptionView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', RedirectView.as_view(pattern_name='expeditions:liste', permanent=False), name='accueil'),
    path('expeditions/', include('ExpeditionAPP.urls')),
    path('vehicules/', include('VehiculeAPP.urls')),
    path('offres/', include('OffreAPP.urls')),
    path('entreprises/', include('EntrepriseApp.urls')),
    # --- Authentification
    path('comptes/inscription/', InscriptionView.as_view(), name='inscription'),
    path('comptes/', include('django.contrib.auth.urls')),
]