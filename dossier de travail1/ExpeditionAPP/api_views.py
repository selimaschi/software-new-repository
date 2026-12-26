from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from config.api_mixins import SuppressionMetierMixin
from config.permissions import IsChargeur, IsOwnerEntrepriseOrAdmin
from OffreAPP.serializers import OffreSerializer

from .filters import ExpeditionFilter
from .models import Expedition
from .serializers import ExpeditionSerializer


# --- Étape A2 : versions APIView, conservées pour comparaison et NON routées -------

class ExpeditionList(APIView):
    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAuthenticated(), IsChargeur()]
        return [IsAuthenticated()]

    def get(self, request):
        return Response(ExpeditionSerializer(Expedition.objects.all(), many=True).data)

    def post(self, request):
        serializer = ExpeditionSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save(entreprise=request.user.entreprise)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class ExpeditionDetail(APIView):
    owner_field = 'entreprise'

    def get_permissions(self):
        if self.request.method in ('PUT', 'PATCH', 'DELETE'):
            return [IsAuthenticated(), IsOwnerEntrepriseOrAdmin()]
        return [IsAuthenticated()]

    def get_object(self, pk):
        expedition = get_object_or_404(Expedition, pk=pk)
        self.check_object_permissions(self.request, expedition)
        return expedition

    def get(self, request, pk):
        return Response(ExpeditionSerializer(self.get_object(pk)).data)

    def _modifier(self, request, pk, partial):
        serializer = ExpeditionSerializer(
            self.get_object(pk), data=request.data, partial=partial, context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def put(self, request, pk):
        return self._modifier(request, pk, partial=False)

    def patch(self, request, pk):
        return self._modifier(request, pk, partial=True)

    def delete(self, request, pk):
        expedition = self.get_object(pk)
        motif = expedition.motif_non_suppression()
        if motif:
            return Response({'detail': motif}, status=status.HTTP_400_BAD_REQUEST)
        expedition.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


# --- Étape A3 et suivantes --------------------------------------------------------

class ExpeditionViewSet(SuppressionMetierMixin, viewsets.ModelViewSet):
    queryset = Expedition.objects.all().order_by('-created_at')
    serializer_class = ExpeditionSerializer
    owner_field = 'entreprise'
    filterset_class = ExpeditionFilter
    search_fields = ['reference', 'description', 'ville_depart', 'ville_arrivee']
    ordering_fields = ['date_souhaitee', 'poids_kg', 'created_at']

    def get_permissions(self):
        if self.action == 'create':
            return [IsAuthenticated(), IsChargeur()]
        if self.action in ('update', 'partial_update', 'destroy', 'offres'):
            return [IsAuthenticated(), IsOwnerEntrepriseOrAdmin()]
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        serializer.save(entreprise=self.request.user.entreprise)

    @action(detail=True, methods=['get'])
    def offres(self, request, pk=None):
        offres = self.get_object().offres.order_by('prix', 'delai_jours')
        return Response(OffreSerializer(offres, many=True).data)
