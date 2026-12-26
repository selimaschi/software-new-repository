from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView
from rest_framework.authtoken.views import obtain_auth_token
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from EntrepriseApp.api_views import EntrepriseViewSet
from EntrepriseApp.views_cbv import InscriptionView
from ExpeditionAPP.api_views import ExpeditionViewSet
from OffreAPP.api_views import OffreViewSet
from VehiculeAPP.api_views import VehiculeViewSet

router = DefaultRouter()
router.register('expeditions', ExpeditionViewSet)
router.register('vehicules', VehiculeViewSet)
router.register('offres', OffreViewSet)
router.register('entreprises', EntrepriseViewSet)

urlpatterns = [
    # --- API REST
    path('api/auth/token/', obtain_auth_token),
    path('api/auth/jwt/', TokenObtainPairView.as_view()),
    path('api/auth/jwt/refresh/', TokenRefreshView.as_view()),
    path('api/', include(router.urls)),
    path('api-auth/', include('rest_framework.urls')),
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