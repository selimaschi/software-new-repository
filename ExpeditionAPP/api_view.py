from rest_framework import viewsets
from ExpeditionAPP.models import Expedition
from ExpeditionAPP.serializers import ExpeditionSerializer
from rest_framework.permissions import IsAuthenticated
from config.permissions import IsChargeur, IsOwnerEntrepriseOrAdmin





class ExpeditionViewSet(viewsets.ModelViewSet):
    
    serializer_class = ExpeditionSerializer
    queryset = Expedition.objects.all().order_by('-created_at')
    def get_permissions(self):
        if self.action == 'create':
            return [IsAuthenticated(), IsChargeur()]
        if self.action in ('update', 'partial_update', 'destroy', 'offres'):
            return [IsAuthenticated(), IsOwnerEntrepriseOrAdmin()]
        return [IsAuthenticated()]
    def perform_create(self, serializer):
        serializer.save(entreprise=self.request.user.entreprise)  