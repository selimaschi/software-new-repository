from rest_framework import permissions

from EntrepriseApp.models import Utilisateur, entreprise_de


class _RoleRequis(permissions.BasePermission):
    role = None

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user and user.is_authenticated
            and user.role == self.role
            and entreprise_de(user) is not None  # sinon rien à quoi rattacher l'objet
        )


class IsChargeur(_RoleRequis):
    role = Utilisateur.Role.CHARGEUR
    message = "Réservé aux chargeurs disposant d'une entreprise."


class IsTransporteur(_RoleRequis):
    role = Utilisateur.Role.TRANSPORTEUR
    message = "Réservé aux transporteurs disposant d'une entreprise."


class IsOwnerEntrepriseOrAdmin(permissions.BasePermission):
    """Objet réservé à l'entreprise propriétaire (attribut `owner_field` de la vue) ou à un admin."""

    message = "Vous n'êtes pas propriétaire de cette ressource."

    def has_object_permission(self, request, view, obj):
        if request.user.role == Utilisateur.Role.ADMIN:
            return True
        entreprise = entreprise_de(request.user)
        champ = getattr(view, 'owner_field', 'entreprise')
        return entreprise is not None and getattr(obj, f'{champ}_id') == entreprise.pk
