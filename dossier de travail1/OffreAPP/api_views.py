from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from config.api_mixins import SuppressionMetierMixin
from config.permissions import IsOwnerEntrepriseOrAdmin, IsTransporteur

from .models import Offre
from .serializers import OffreSerializer


class OffreViewSet(SuppressionMetierMixin, viewsets.ModelViewSet):
    queryset = Offre.objects.all().order_by('-created_at')
    serializer_class = OffreSerializer
    owner_field = 'transporteur'
    filterset_fields = ['expedition', 'statut', 'transporteur']
    ordering_fields = ['prix', 'delai_jours', 'date_proposition']

    def get_queryset(self):
        return super().get_queryset().visibles_par(self.request.user)

    def get_permissions(self):
        if self.action == 'create':
            return [IsAuthenticated(), IsTransporteur()]
        if self.action in ('update', 'partial_update', 'destroy'):
            return [IsAuthenticated(), IsOwnerEntrepriseOrAdmin()]
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        serializer.save(transporteur=self.request.user.entreprise)
