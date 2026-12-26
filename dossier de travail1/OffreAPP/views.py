from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods

from EntrepriseApp.decorators import transporteur_requis

from .forms import OffreForm
from .models import Offre


def liste_offres(request):
    offres = (
        Offre.objects
        .visibles_par(request.user)
        .select_related('expedition', 'transporteur', 'vehicule')
        .order_by('-created_at')
    )
    return render(request, 'offres/liste.html', {'offres': offres})


def detail_offre(request, pk):
    offre = get_object_or_404(
        Offre.objects.visibles_par(request.user)
        .select_related('expedition__entreprise', 'transporteur', 'vehicule'),
        pk=pk,
    )
    return render(
        request,
        'offres/detail.html',
        {'offre': offre, 'peut_supprimer': offre.statut != Offre.Statut.ACCEPTEE},
    )


@transporteur_requis
@require_http_methods(['GET', 'POST'])
def supprimer_offre(request, pk):
    """GET : page de confirmation (aucun effet). POST : suppression réelle."""
    offre = get_object_or_404(
        Offre.objects.select_related('expedition', 'transporteur'),
        pk=pk, transporteur=request.user.entreprise,
    )

    if offre.statut == Offre.Statut.ACCEPTEE:
        messages.error(request, "Une offre acceptée ne peut pas être supprimée.")
        return redirect('offres:detail', pk=offre.pk)

    if request.method == 'POST':
        numero = offre.pk
        offre.delete()
        messages.success(request, f'Offre n°{numero} supprimée.')
        return redirect('offres:liste')

    return render(
        request,
        'confirmer_suppression.html',
        {
            'titre': f"Supprimer l'offre n°{offre.pk}",
            'objet': str(offre),
            'consequence': 'Cette action est définitive.',
            'url_annuler': 'offres:detail',
            'arg_annuler': offre.pk,
        },
    )


@transporteur_requis
def creer_offre(request):
    entreprise = request.user.entreprise
    if request.method == 'POST':
        form = OffreForm(request.POST, entreprise=entreprise)
        if form.is_valid():
            offre = form.save(commit=False)
            offre.transporteur = entreprise  # fixé côté serveur
            offre.save()
            messages.success(request, f'Offre n°{offre.pk} créée.')
            return redirect('offres:detail', pk=offre.pk)
    else:
        form = OffreForm(entreprise=entreprise)
    return render(
        request,
        'formulaire.html',
        {
            'form': form,
            'titre': 'Nouvelle offre',
            'libelle_bouton': 'Créer',
            'url_annuler': reverse('offres:liste'),
        },
    )


@transporteur_requis
def modifier_offre(request, pk):
    offre = get_object_or_404(Offre, pk=pk, transporteur=request.user.entreprise)
    if request.method == 'POST':
        form = OffreForm(request.POST, instance=offre)
        if form.is_valid():
            form.save()
            messages.success(request, f'Offre n°{offre.pk} modifiée.')
            return redirect('offres:detail', pk=offre.pk)
    else:
        form = OffreForm(instance=offre)
    return render(
        request,
        'formulaire.html',
        {
            'form': form,
            'titre': f"Modifier l'offre n°{offre.pk}",
            'libelle_bouton': 'Enregistrer',
            'url_annuler': reverse('offres:detail', args=[offre.pk]),
        },
    )
