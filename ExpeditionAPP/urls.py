from django.urls import path

from . import views, views_cbv

app_name = 'expeditions'

urlpatterns = [
    # --- Version CBV (avant les routes <str:reference>/ pour éviter la collision avec "cbv/")
    path('cbv/', views_cbv.ExpeditionListView.as_view(), name='liste_cbv'),
    path('cbv/creer/', views_cbv.ExpeditionCreateView.as_view(), name='creer_cbv'),
    path('cbv/<str:reference>/', views_cbv.ExpeditionDetailView.as_view(), name='detail_cbv'),
    path('cbv/<str:reference>/modifier/', views_cbv.ExpeditionUpdateView.as_view(), name='modifier_cbv'),
    path('cbv/<str:reference>/supprimer/', views_cbv.ExpeditionDeleteView.as_view(), name='supprimer_cbv'),
    # --- Version FBV
    path('', views.liste_expeditions, name='liste'),
    path('creer/', views.creer_expedition, name='creer'),  # avant <str:reference>/
    path('<str:reference>/', views.detail_expedition, name='detail'),
    path('<str:reference>/modifier/', views.modifier_expedition, name='modifier'),
    path('<str:reference>/supprimer/', views.supprimer_expedition, name='supprimer'),
]