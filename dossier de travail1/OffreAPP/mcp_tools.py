from typing import Annotated

from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field

from config.mcp import mcp
from config.mcp_auth import entreprise_courante
from config.mcp_utils import enregistrer
from ExpeditionAPP.models import Expedition

from .models import Offre
from .serializers import OffreSerializer


@mcp.tool()
def proposer_offre(
    reference: Annotated[str, Field(description="Référence de l'expédition, ex. EXP-26-00001")],
    vehicule_id: Annotated[int, Field(description="Identifiant d'un de vos véhicules (voir mes_vehicules)")],
    prix_tnd: Annotated[float, Field(description='Prix proposé en dinars tunisiens')],
    delai_jours: Annotated[int, Field(description='Délai de livraison en jours')],
) -> dict:
    """Propose une offre sur une expédition publiée, au nom de l'entreprise connectée."""
    entreprise = entreprise_courante('transporteur')
    expedition = Expedition.objects.filter(reference=reference).first()
    if expedition is None:
        raise ToolError(f'Aucune expédition {reference}.')
    serializer = OffreSerializer(
        data={'expedition': expedition.pk, 'vehicule': vehicule_id,
              'prix': prix_tnd, 'delai_jours': delai_jours},
        context={'entreprise': entreprise},
    )
    # transporteur : décidé côté serveur, jamais par l'IA
    return enregistrer(serializer, transporteur=entreprise)


@mcp.tool(annotations=ToolAnnotations(destructive_hint=True))
def retirer_offre(
    offre_id: Annotated[int, Field(description="Identifiant d'une de vos offres encore proposées")],
) -> str:
    """Supprime définitivement une offre « proposée » de votre entreprise."""
    entreprise = entreprise_courante('transporteur')
    offre = Offre.objects.filter(pk=offre_id, transporteur=entreprise).first()
    if offre is None:
        raise ToolError(f'Offre {offre_id} introuvable.')
    if offre.statut != Offre.Statut.PROPOSEE:
        raise ToolError('Seule une offre « proposée » peut être retirée.')
    offre.delete()
    return f'Offre {offre_id} retirée.'
