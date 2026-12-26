from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from config.api_mixins import SuppressionMetierMixin
from config.permissions import IsOwnerEntrepriseOrAdmin, IsTransporteur

from .models import Vehicule
from .serializers import VehiculeSerializer


class VehiculeViewSet(SuppressionMetierMixin, viewsets.ModelViewSet):
    queryset = Vehicule.objects.all().order_by('immatriculation')
    serializer_class = VehiculeSerializer
    owner_field = 'entreprise'
    filterset_fields = ['type_vehicule', 'disponible', 'entreprise']
    search_fields = ['immatriculation']
    ordering_fields = ['capacite_kg', 'created_at']

    def get_permissions(self):
        if self.action == 'create':
            return [IsAuthenticated(), IsTransporteur()]
        if self.action in ('update', 'partial_update', 'destroy'):
            return [IsAuthenticated(), IsOwnerEntrepriseOrAdmin()]
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        serializer.save(entreprise=self.request.user.entreprise)
