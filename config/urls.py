from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

from EntrepriseApp.views_cbv import InscriptionView
from rest_framework import routers
from ExpeditionAPP.api_view import ExpeditionViewSet
from rest_framework.routers import DefaultRouter
from VehiculeAPP.api_view import VehiculeViewSet
from EntrepriseApp.api_view import EntrepriseViewSet
from OffreAPP.api_view import OffreViewSet  
from django.urls import path, include
from rest_framework.authtoken.views import obtain_auth_token

# Importation de l'API ViewSet pour les offres

router = DefaultRouter()
router.register('expeditions', ExpeditionViewSet) 
router.register('vehicules', VehiculeViewSet)
router.register('entreprises', EntrepriseViewSet)
router.register('offres', OffreViewSet)
  # Ajout de la route pour les entreprises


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
    path('api/', include(router.urls)),
    path('api-auth/', include('rest_framework.urls')),
    path('api/auth/token/', obtain_auth_token),# Ajout de l'API REST
]