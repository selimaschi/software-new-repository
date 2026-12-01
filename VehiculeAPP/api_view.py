from rest_framework import viewsets
from vehiculeAPP.models import Vehicule
from vehiculeAPP.serializers import VehiculeSerializer
from rest_framework.permissions import IsAuthenticated
from config.permissions import IsTransporteur, IsOwnerEntrepriseOrAdmin





class VehiculeViewSet(viewsets.ModelViewSet):
    
    serializer_class = VehiculeSerializer
    queryset = Vehicule.objects.all().order_by('-created_at')
    def get_permissions(self):
        if self.action == 'create':
            return [IsAuthenticated(), IsTransporteur()]
        if self.action in ('update', 'partial_update', 'destroy'):
            return [IsAuthenticated(), IsOwnerEntrepriseOrAdmin()]
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        serializer.save(entreprise=self.request.user.entreprise)
