import django_filters

from .models import Expedition


class ExpeditionFilter(django_filters.FilterSet):
    # ?date_souhaitee_after=AAAA-MM-JJ&date_souhaitee_before=AAAA-MM-JJ
    date_souhaitee = django_filters.DateFromToRangeFilter()

    class Meta:
        model = Expedition
        fields = ['statut', 'ville_depart', 'ville_arrivee', 'entreprise']
