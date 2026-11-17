from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods

from OffreAPP.models import Offre

from .forms import VehiculeForm
from .models import Vehicule


def _a_offre_acceptee(vehicule):
    return vehicule.offres.filter(statut=Offre.Statut.ACCEPTEE).exists()


def liste_vehicules(request):
    vehicules = Vehicule.objects.select_related('entreprise').order_by('immatriculation')
    return render(request, 'vehicules/liste.html', {'vehicules': vehicules})


def detail_vehicule(request, pk):
    vehicule = get_object_or_404(Vehicule.objects.select_related('entreprise'), pk=pk)
    offres = (
        vehicule.offres
        .select_related('expedition', 'transporteur')
        .order_by('-date_proposition', '-created_at')
    )
    return render(
        request,
        'vehicules/detail.html',
        {
            'vehicule': vehicule,
            'offres': offres,
            'peut_supprimer': not _a_offre_acceptee(vehicule),
        },
    )


@require_http_methods(['GET', 'POST'])
def supprimer_vehicule(request, pk):
    """GET : page de confirmation (aucun effet). POST : suppression réelle."""
    vehicule = get_object_or_404(Vehicule, pk=pk)

    if _a_offre_acceptee(vehicule):
        messages.error(
            request,
            f'Le véhicule {vehicule.immatriculation} est lié à une offre acceptée : suppression refusée.',
        )
        return redirect('vehicules:detail', pk=vehicule.pk)

    if request.method == 'POST':
        immatriculation = vehicule.immatriculation
        vehicule.delete()
        messages.success(request, f'Véhicule {immatriculation} supprimé.')
        return redirect('vehicules:liste')

    return render(
        request,
        'confirmer_suppression.html',
        {
            'titre': f'Supprimer le véhicule {vehicule.immatriculation}',
            'objet': str(vehicule),
            'consequence': f'{vehicule.offres.count()} offre(s) liée(s) seront également supprimée(s).',
            'url_annuler': 'vehicules:detail',
            'arg_annuler': vehicule.pk,
        },
    )


def creer_vehicule(request):
    if request.method == 'POST':
        form = VehiculeForm(request.POST)
        if form.is_valid():
            vehicule = form.save()
            messages.success(request, f'Véhicule {vehicule.immatriculation} créé.')
            return redirect('vehicules:detail', pk=vehicule.pk)
    else:
        form = VehiculeForm()
    return render(
        request,
        'formulaire.html',
        {
            'form': form,
            'titre': 'Nouveau véhicule',
            'libelle_bouton': 'Créer',
            'url_annuler': reverse('vehicules:liste'),
        },
    )


def modifier_vehicule(request, pk):
    vehicule = get_object_or_404(Vehicule, pk=pk)
    if request.method == 'POST':
        form = VehiculeForm(request.POST, instance=vehicule)
        if form.is_valid():
            form.save()
            messages.success(request, f'Véhicule {vehicule.immatriculation} modifié.')
            return redirect('vehicules:detail', pk=vehicule.pk)
    else:
        form = VehiculeForm(instance=vehicule)
    return render(
        request,
        'formulaire.html',
        {
            'form': form,
            'titre': f'Modifier le véhicule {vehicule.immatriculation}',
            'libelle_bouton': 'Enregistrer',
            'url_annuler': reverse('vehicules:detail', args=[vehicule.pk]),
        },
    )
