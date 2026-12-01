from config.permissions import (
    IsTransporteur, IsOwnerEntrepriseOrAdmin, is_admin, get_entreprise,
    ROLE_TRANSPORTEUR, ROLE_CHARGEUR,
)

class OffreViewSet(viewsets.ModelViewSet):
    serializer_class = OffreSerializer
    queryset = Offre.objects.all().order_by('-created_at')
    owner_field = 'transporteur'   # lu par IsOwnerEntrepriseOrAdmin

    def get_permissions(self):
        if self.action == 'create':
            return [IsAuthenticated(), IsTransporteur()]
        if self.action in ('update', 'partial_update', 'destroy'):
            return [IsAuthenticated(), IsOwnerEntrepriseOrAdmin()]
        return [IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        queryset = Offre.objects.all().order_by('-created_at')
        if is_admin(user):
            return queryset
        entreprise = get_entreprise(user)
        if user.role == ROLE_TRANSPORTEUR:
            return queryset.filter(transporteur=entreprise)
        if user.role == ROLE_CHARGEUR:
            return queryset.filter(expedition__entreprise=entreprise)
        return queryset.none()

    def perform_create(self, serializer):
        serializer.save(transporteur=self.request.user.entreprise)