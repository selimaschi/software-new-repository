from django.urls import path

from . import views, views_cbv

app_name = 'vehicules'

urlpatterns = [
    # --- Version FBV
    path('', views.liste_vehicules, name='liste'),
    path('creer/', views.creer_vehicule, name='creer'),
    path('<int:pk>/', views.detail_vehicule, name='detail'),
    path('<int:pk>/modifier/', views.modifier_vehicule, name='modifier'),
    path('<int:pk>/supprimer/', views.supprimer_vehicule, name='supprimer'),
    # --- Version CBV
    path('cbv/', views_cbv.VehiculeListView.as_view(), name='liste_cbv'),
    path('cbv/creer/', views_cbv.VehiculeCreateView.as_view(), name='creer_cbv'),
    path('cbv/<int:pk>/', views_cbv.VehiculeDetailView.as_view(), name='detail_cbv'),
    path('cbv/<int:pk>/modifier/', views_cbv.VehiculeUpdateView.as_view(), name='modifier_cbv'),
    path('cbv/<int:pk>/supprimer/', views_cbv.VehiculeDeleteView.as_view(), name='supprimer_cbv'),
]