"""Équivalents FBV des mixins de EntrepriseApp/mixins.py."""
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def _type_requis(type_entreprise):
    def decorateur(vue):
        @wraps(vue)
        @login_required
        def enveloppe(request, *args, **kwargs):
            entreprise = getattr(request.user, 'entreprise', None)
            if entreprise is None or entreprise.type_entreprise != type_entreprise:
                raise PermissionDenied
            return vue(request, *args, **kwargs)
        return enveloppe
    return decorateur


transporteur_requis = _type_requis('transporteur')
chargeur_requis = _type_requis('chargeur')
