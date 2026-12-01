from rest_framework import permissions

ROLE_ADMIN = 'administrateur'   # ← adaptez à la valeur réelle de votre modèle
ROLE_CHARGEUR = 'chargeur'
ROLE_TRANSPORTEUR = 'transporteur'


def is_admin(user):
    return bool(user and user.is_authenticated and user.role == ROLE_ADMIN)


def get_entreprise(user):
    """Entreprise de l'utilisateur, ou None (cas d'un admin sans entreprise).
    Si vous avez défini un related_name, remplacez 'entreprise' ici."""
    return getattr(user, 'entreprise', None)


class IsChargeur(permissions.BasePermission):
    """Autorise uniquement les utilisateurs dont le rôle est « chargeur »."""
    message = "Réservé aux chargeurs."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == ROLE_CHARGEUR
        )


class IsTransporteur(permissions.BasePermission):
    """Autorise uniquement les utilisateurs dont le rôle est « transporteur »."""
    message = "Réservé aux transporteurs."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == ROLE_TRANSPORTEUR
        )


class IsOwnerEntrepriseOrAdmin(permissions.BasePermission):
    """Accès à un objet réservé à l'entreprise propriétaire (ou à un admin).
    Le nom du champ propriétaire se règle via `owner_field` sur la vue
    (par défaut 'entreprise' ; 'transporteur' pour Offre)."""
    message = "Vous n'êtes pas propriétaire de cette ressource."

    def has_object_permission(self, request, view, obj):
        if is_admin(request.user):
            return True
        entreprise = get_entreprise(request.user)
        if entreprise is None:
            return False
        owner_field = getattr(view, 'owner_field', 'entreprise')
        return getattr(obj, owner_field) == entreprise