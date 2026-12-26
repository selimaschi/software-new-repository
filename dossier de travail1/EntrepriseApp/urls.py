from django.urls import path

from . import views, views_cbv

app_name = 'entreprises'

urlpatterns = [
    # --- Version FBV
    path('', views.liste_entreprises, name='liste'),
    path('creer/', views.creer_entreprise, name='creer'),
    path('<int:pk>/', views.detail_entreprise, name='detail'),
    path('<int:pk>/modifier/', views.modifier_entreprise, name='modifier'),
    # --- Version CBV
    path('ajouter/', views_cbv.EntrepriseCreateView.as_view(), name='ajouter'),
    path('cbv/', views_cbv.EntrepriseListView.as_view(), name='liste_cbv'),
    path('cbv/creer/', views_cbv.EntrepriseCreateView.as_view(), name='creer_cbv'),
    path('cbv/<int:pk>/', views_cbv.EntrepriseDetailView.as_view(), name='detail_cbv'),
    path('cbv/<int:pk>/modifier/', views_cbv.EntrepriseUpdateView.as_view(), name='modifier_cbv'),
]