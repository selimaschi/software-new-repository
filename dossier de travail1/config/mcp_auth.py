from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken as MCPAccessToken
from mcp.server.mcpserver.exceptions import ToolError
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.tokens import AccessToken

from EntrepriseApp.models import Utilisateur, entreprise_de


class JWTTokenVerifier:
    """Vérifie le jeton d'accès SimpleJWT envoyé dans l'en-tête Authorization: Bearer."""

    async def verify_token(self, token: str) -> MCPAccessToken | None:
        try:
            jwt = AccessToken(token)  # signature + expiration + type « access »
        except TokenError:
            return None
        user_id = jwt[api_settings.USER_ID_CLAIM]
        if not await Utilisateur.objects.filter(pk=user_id, is_active=True).aexists():
            return None
        return MCPAccessToken(token=token, client_id='transconnect', subject=str(user_id),
                              scopes=[], expires_at=jwt['exp'])


def utilisateur_courant() -> Utilisateur:
    """Équivalent MCP de request.user."""
    access = get_access_token()
    if access is None:
        raise ToolError('Utilisateur non authentifié.')
    return Utilisateur.objects.select_related('entreprise').get(pk=access.subject, is_active=True)


def entreprise_courante(type_requis: str | None = None):
    """Équivalent MCP de request.user.entreprise + IsChargeur / IsTransporteur."""
    entreprise = entreprise_de(utilisateur_courant())
    if entreprise is None:
        raise ToolError("Votre compte n'est associé à aucune entreprise.")
    if type_requis and entreprise.type_entreprise != type_requis:
        raise ToolError(f'Action réservée aux entreprises de type {type_requis}.')
    return entreprise
