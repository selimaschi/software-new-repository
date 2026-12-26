from django.conf import settings
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver import MCPServer

from config.mcp_auth import JWTTokenVerifier

mcp = MCPServer(
    'TransConnect',
    instructions='Serveur MCP de la plateforme TransConnect (fret routier en Tunisie).',
    token_verifier=JWTTokenVerifier(),
    auth=AuthSettings(
        issuer_url=settings.SITE_URL,
        resource_server_url=f'{settings.SITE_URL}/mcp',
        validate_token_resource=False,
    ),
)

# Enregistrement des outils de chaque application (même rôle que le router DRF)
import ExpeditionAPP.mcp_tools  # noqa: E402,F401
import VehiculeAPP.mcp_tools  # noqa: E402,F401
import OffreAPP.mcp_tools  # noqa: E402,F401
import EntrepriseApp.mcp_tools  # noqa: E402,F401
