from datetime import timedelta

from django.db.models import Count, Q
from django.urls import reverse
from django.utils import timezone

from EntrepriseApp.models import Entreprise
from ExpeditionAPP.models import Expedition
from OffreAPP.models import Offre
from VehiculeAPP.models import Vehicule


def _lien(objet):
    meta = objet._meta
    return reverse(
        f'admin:{meta.app_label}_{meta.model_name}_change', args=[objet.pk]
    )


def _controle(titre, regle, scenario, anomalies):
    return {
        'titre': titre,
        'regle': regle,
        'scenario': scenario,
        'anomalies': anomalies,
        'nombre': len(anomalies),
    }


def controle_offres_orphelines():
    offres = (
        Offre.objects
        .filter(
            Q(statut=Offre.Statut.PROPOSEE) & ~Q(expedition__statut=Expedition.Statut.PUBLIEE)
            | Q(statut=Offre.Statut.ACCEPTEE)
            & ~Q(
                expedition__statut__in=[
                    Expedition.Statut.ATTRIBUEE,
                    Expedition.Statut.EN_COURS,
                    Expedition.Statut.LIVREE,
                ]
            )
        )
        .select_related('expedition', 'transporteur')
    )
    anomalies = [
        {
            'libelle': (
                f'Offre n°{o.pk} ({o.get_statut_display()}) de '
                f'{o.transporteur.raison_sociale} sur {o.expedition.reference} '
                f'({o.expedition.get_statut_display()})'
            ),
            'url': _lien(o),
        }
        for o in offres
    ]
    return _controle(
        'Offres orphelines',
        "Règles 3 et 5 : une offre proposée n'existe que sur une expédition publiée ; une offre acceptée que sur une expédition attribuée, en cours ou livrée.",
        "Un .update(statut='annulee') sur des expéditions ne déclenche pas save() : les offres restent proposées ou acceptées.",
        anomalies,
    )


def controle_expeditions_bloquees():
    limite = timezone.now() - timedelta(days=7)
    expeditions = (
        Expedition.objects
        .filter(statut=Expedition.Statut.PUBLIEE, created_at__lt=limite)
        .select_related('entreprise')
    )
    anomalies = [
        {
            'libelle': (
                f'{e.reference} ({e.ville_depart} → {e.ville_arrivee}) publiée par '
                f'{e.entreprise.raison_sociale} le {e.created_at:%d/%m/%Y}'
            ),
            'url': _lien(e),
        }
        for e in expeditions
    ]
    return _controle(
        'Expéditions bloquées',
        "Règle 5 : une expédition dont une offre est acceptée doit passer à attribuée ; sinon elle reste publiée indéfiniment.",
        "Une offre acceptée via .update() laisse l'expédition à « publiée » : personne ne s'en aperçoit pendant des jours.",
        anomalies,
    )


def controle_transporteurs_sans_flotte():
    transporteurs = (
        Entreprise.objects
        .filter(type_entreprise=Entreprise.TypeEntreprise.TRANSPORTEUR)
        .annotate(nb_vehicules=Count('vehicules'))
        .filter(nb_vehicules=0)
    )
    anomalies = [
        {'libelle': f'{t.raison_sociale} ({t.matricule_fiscal})', 'url': _lien(t)}
        for t in transporteurs
    ]
    return _controle(
        'Transporteurs sans flotte',
        "Règles 1, 2 et 6 : un transporteur ne peut proposer une offre qu'avec un de ses véhicules.",
        "Une suppression en masse de véhicules ou un import par bulk_create() d'entreprises laisse des transporteurs sans aucun véhicule.",
        anomalies,
    )


def controle_incoherence_disponibilite():
    vehicules = (
        Vehicule.objects
        .filter(disponible=True, offres__statut=Offre.Statut.ACCEPTEE)
        .distinct()
        .select_related('entreprise')
    )
    anomalies = [
        {
            'libelle': f"{v.immatriculation} ({v.entreprise.raison_sociale}) est disponible alors qu'une de ses offres est acceptée",
            'url': _lien(v),
        }
        for v in vehicules
    ]
    return _controle(
        'Incohérence de disponibilité',
        "Règle 6 : un véhicule engagé sur une offre acceptée ne doit plus être proposé sur une nouvelle offre.",
        "Le statut d'une offre passé à « acceptée » par .update() ne met pas le véhicule à indisponible, ou un .update(disponible=True) global le remet disponible.",
        anomalies,
    )


def controle_doublons_proposition():
    doublons = (
        Offre.objects
        .filter(statut=Offre.Statut.PROPOSEE)
        .values('expedition__reference', 'transporteur__raison_sociale')
        .annotate(nb=Count('id'))
        .filter(nb__gt=1)
        .order_by('expedition__reference')
    )
    anomalies = [
        {
            'libelle': (
                f'{d["transporteur__raison_sociale"]} a {d["nb"]} offres proposées '
                f'sur {d["expedition__reference"]}'
            ),
            'url': None,
        }
        for d in doublons
    ]
    return _controle(
        'Doublons de proposition',
        "Règle 4 : une entreprise ne peut pas avoir deux offres au statut proposée sur la même expédition.",
        "Un import par bulk_create() ou un .update(statut='proposee') sur des offres retirées contourne clean().",
        anomalies,
    )


def controle_cascade_non_appliquee():
    expeditions = (
        Expedition.objects
        .filter(statut=Expedition.Statut.PUBLIEE, offres__statut=Offre.Statut.ACCEPTEE)
        .distinct()
        .select_related('entreprise')
    )
    anomalies = [
        {
            'libelle': f"{e.reference} est restée « publiée » alors qu'une de ses offres est acceptée",
            'url': _lien(e),
        }
        for e in expeditions
    ]
    return _controle(
        "Cascade d'acceptation non appliquée (expédition)",
        "Règle 5 : l'acceptation d'une offre doit faire passer l'expédition à attribuée.",
        "Offre.objects.filter(pk=...).update(statut='acceptee') écrit directement en SQL : save() n'est jamais appelé.",
        anomalies,
    )


def controle_offres_non_refusees():
    offres = (
        Offre.objects
        .filter(statut=Offre.Statut.PROPOSEE, expedition__offres__statut=Offre.Statut.ACCEPTEE)
        .distinct()
        .select_related('expedition', 'transporteur')
    )
    anomalies = [
        {
            'libelle': (
                f'Offre n°{o.pk} de {o.transporteur.raison_sociale} toujours proposée '
                f'sur {o.expedition.reference} qui a déjà une offre acceptée'
            ),
            'url': _lien(o),
        }
        for o in offres
    ]
    return _controle(
        "Cascade d'acceptation non appliquée (autres offres)",
        "Règle 5 : les autres offres proposées doivent passer à refusée quand une offre est acceptée.",
        "Même cause que le contrôle précédent : l'acceptation par .update() ne refuse pas les offres concurrentes.",
        anomalies,
    )


def controles_integrite():
    return [
        controle_offres_orphelines(),
        controle_expeditions_bloquees(),
        controle_transporteurs_sans_flotte(),
        controle_incoherence_disponibilite(),
        controle_doublons_proposition(),
        controle_cascade_non_appliquee(),
        controle_offres_non_refusees(),
    ]