from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from .models import Offre


def liste_offres(request):
    offres = (
        Offre.objects
        .select_related('expedition', 'transporteur', 'vehicule')
        .order_by('-created_at')
    )
    return render(request, 'offres/liste.html', {'offres': offres})


def detail_offre(request, pk):
    offre = get_object_or_404(
        Offre.objects.select_related('expedition__entreprise', 'transporteur', 'vehicule'),
        pk=pk,
    )
    return render(
        request,
        'offres/detail.html',
        {'offre': offre, 'peut_supprimer': offre.statut != Offre.Statut.ACCEPTEE},
    )


@require_http_methods(['GET', 'POST'])
def supprimer_offre(request, pk):
    """GET : page de confirmation (aucun effet). POST : suppression réelle."""
    offre = get_object_or_404(Offre.objects.select_related('expedition', 'transporteur'), pk=pk)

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
            'titre': f'Supprimer l\'offre n°{offre.pk}',
            'objet': str(offre),
            'consequence': 'Cette action est définitive.',
            'url_annuler': 'offres:detail',
            'arg_annuler': offre.pk,
        },
    )
