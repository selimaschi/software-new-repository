from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods

from EntrepriseApp.decorators import chargeur_requis

from .forms import ExpeditionForm
from .models import Expedition

STATUTS_SUPPRIMABLES = (Expedition.Statut.PUBLIEE, Expedition.Statut.ANNULEE)


def liste_expeditions(request):
    expeditions = (
        Expedition.objects
        .filter(statut=Expedition.Statut.PUBLIEE)
        .select_related('entreprise')
        .order_by('-created_at')
    )
    return render(request, 'expeditions/liste.html', {'expeditions': expeditions})


def detail_expedition(request, reference):
    expedition = get_object_or_404(
        Expedition.objects.select_related('entreprise'), reference=reference
    )
    offres = (
        expedition.offres
        .visibles_par(request.user)
        .select_related('transporteur', 'vehicule')
        .order_by('-date_proposition', '-created_at')
    )
    return render(
        request,
        'expeditions/detail.html',
        {
            'expedition': expedition,
            'offres': offres,
            'peut_supprimer': expedition.statut in STATUTS_SUPPRIMABLES,
        },
    )


@chargeur_requis
@require_http_methods(['GET', 'POST'])
def supprimer_expedition(request, reference):
    """GET : page de confirmation (aucun effet). POST : suppression réelle."""
    expedition = get_object_or_404(
        Expedition, reference=reference, entreprise=request.user.entreprise
    )

    if expedition.statut not in STATUTS_SUPPRIMABLES:
        messages.error(
            request,
            f"L'expédition {expedition.reference} est « {expedition.get_statut_display()} » : "
            "seules les expéditions publiées ou annulées peuvent être supprimées.",
        )
        return redirect('expeditions:detail', reference=expedition.reference)

    if request.method == 'POST':
        expedition.delete()
        messages.success(request, f'Expédition {reference} supprimée.')
        return redirect('expeditions:liste')

    return render(
        request,
        'confirmer_suppression.html',
        {
            'titre': f"Supprimer l'expédition {expedition.reference}",
            'objet': f'{expedition.reference} — {expedition.ville_depart} → {expedition.ville_arrivee}',
            'consequence': f'{expedition.offres.count()} offre(s) liée(s) seront également supprimée(s).',
            'url_annuler': 'expeditions:detail',
            'arg_annuler': expedition.reference,
        },
    )


@chargeur_requis
def creer_expedition(request):
    entreprise = request.user.entreprise
    if request.method == 'POST':
        form = ExpeditionForm(request.POST, entreprise=entreprise)
        if form.is_valid():
            expedition = form.save(commit=False)
            expedition.entreprise = entreprise  # fixé côté serveur
            expedition.save()
            messages.success(request, f'Expédition {expedition.reference} créée.')
            return redirect('expeditions:detail', reference=expedition.reference)
    else:
        form = ExpeditionForm(entreprise=entreprise)
    return render(
        request,
        'formulaire.html',
        {
            'form': form,
            'titre': 'Nouvelle expédition',
            'libelle_bouton': 'Créer',
            'url_annuler': reverse('expeditions:liste'),
        },
    )


@chargeur_requis
def modifier_expedition(request, reference):
    expedition = get_object_or_404(
        Expedition, reference=reference, entreprise=request.user.entreprise
    )
    if request.method == 'POST':
        form = ExpeditionForm(request.POST, instance=expedition)
        if form.is_valid():
            form.save()
            messages.success(request, f'Expédition {expedition.reference} modifiée.')
            return redirect('expeditions:detail', reference=expedition.reference)
    else:
        form = ExpeditionForm(instance=expedition)
    return render(
        request,
        'formulaire.html',
        {
            'form': form,
            'titre': f"Modifier l'expédition {expedition.reference}",
            'libelle_bouton': 'Enregistrer',
            'url_annuler': reverse('expeditions:detail', args=[expedition.reference]),
        },
    )
