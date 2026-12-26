from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from config.mcp import mcp
from config.mcp_auth import entreprise_courante

from .models import Vehicule
from .serializers import VehiculeSerializer


@mcp.tool(annotations=ToolAnnotations(read_only_hint=True))
def mes_vehicules() -> list[dict]:
    """Liste les véhicules de l'entreprise de l'utilisateur connecté (transporteur)."""
    entreprise = entreprise_courante('transporteur')
    return VehiculeSerializer(entreprise.vehicules.order_by('immatriculation'), many=True).data


@mcp.tool(annotations=ToolAnnotations(idempotent_hint=True))
def changer_disponibilite(vehicule_id: int, disponible: bool) -> dict:
    """Rend un de VOS véhicules disponible ou indisponible pour de nouvelles offres."""
    entreprise = entreprise_courante('transporteur')
    try:
        # Filtre sur le propriétaire : un identifiant choisi par le LLM n'est pas une autorisation
        vehicule = Vehicule.objects.get(pk=vehicule_id, entreprise=entreprise)
    except Vehicule.DoesNotExist:
        raise ToolError(f'Véhicule {vehicule_id} introuvable.')
    vehicule.disponible = disponible
    vehicule.save(update_fields=['disponible', 'updated_at'])
    return VehiculeSerializer(vehicule).data
