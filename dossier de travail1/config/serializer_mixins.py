import copy

from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from EntrepriseApp.models import entreprise_de


class ModelCleanMixin:
    """Fait appliquer par le serializer le clean() du modèle (erreur -> 400).

    `owner_field` est le champ propriétaire fixé côté serveur : il est posé sur
    l'instance en mémoire pour que clean() puisse le contrôler à la création.
    L'entreprise vient de context['entreprise'] (MCP) ou de la requête (API).
    """

    owner_field = None

    def entreprise_connectee(self):
        if 'entreprise' in self.context:
            return self.context['entreprise']
        request = self.context.get('request')
        return entreprise_de(request.user) if request else None

    def validate(self, attrs):
        attrs = super().validate(attrs)
        instance = copy.copy(self.instance) if self.instance else self.Meta.model()
        for champ, valeur in attrs.items():
            setattr(instance, champ, valeur)
        if self.instance is None and self.owner_field:
            entreprise = self.entreprise_connectee()
            if entreprise is None:
                raise serializers.ValidationError("Aucune entreprise associée à ce compte.")
            setattr(instance, self.owner_field, entreprise)
        try:
            instance.clean()
        except DjangoValidationError as exc:
            raise serializers.ValidationError(serializers.as_serializer_error(exc))
        return attrs
