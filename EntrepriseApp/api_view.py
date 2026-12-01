from rest_framework import viewsets
from EntrepriseAPP.models import Entreprise
from EntrepriseAPP.serializers import EntrepriseSerializer






class EntrepriseViewSet(viewsets.ModelViewSet):
    serializer_class = EntrepriseSerializer
    queryset = Entreprise.objects.all().order_by('-created_at')

    