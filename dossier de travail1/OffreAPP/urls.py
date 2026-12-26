from django.urls import path

from . import views, views_cbv

app_name = 'offres'

urlpatterns = [
    # --- Version FBV
    path('', views.liste_offres, name='liste'),
    path('creer/', views.creer_offre, name='creer'),
    path('<int:pk>/', views.detail_offre, name='detail'),
    path('<int:pk>/modifier/', views.modifier_offre, name='modifier'),
    path('<int:pk>/supprimer/', views.supprimer_offre, name='supprimer'),
    # --- Version CBV
    path('cbv/', views_cbv.OffreListView.as_view(), name='liste_cbv'),
    path('cbv/creer/', views_cbv.OffreCreateView.as_view(), name='creer_cbv'),
    path('cbv/<int:pk>/', views_cbv.OffreDetailView.as_view(), name='detail_cbv'),
    path('cbv/<int:pk>/modifier/', views_cbv.OffreUpdateView.as_view(), name='modifier_cbv'),
    path('cbv/<int:pk>/supprimer/', views_cbv.OffreDeleteView.as_view(), name='supprimer_cbv'),
]