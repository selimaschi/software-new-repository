from django.contrib import messages
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .forms import EntrepriseForm
from .models import Entreprise


def liste_entreprises(request):
    entreprises = (
        Entreprise.objects
        .select_related('utilisateur')
        .annotate(
            nb_vehicules=Count('vehicules', distinct=True),
            nb_expeditions=Count('expeditions', distinct=True),
        )
        .order_by('raison_sociale')
    )
    return render(request, 'entreprises/liste.html', {'entreprises': entreprises})


def detail_entreprise(request, pk):
    entreprise = get_object_or_404(Entreprise.objects.select_related('utilisateur'), pk=pk)
    vehicules = entreprise.vehicules.order_by('immatriculation')
    expeditions = entreprise.expeditions.order_by('-created_at')
    return render(
        request,
        'entreprises/detail.html',
        {'entreprise': entreprise, 'vehicules': vehicules, 'expeditions': expeditions},
    )


def creer_entreprise(request):
    if request.method == 'POST':
        form = EntrepriseForm(request.POST)
        if form.is_valid():
            entreprise = form.save()
            messages.success(request, f'Entreprise {entreprise.raison_sociale} créée.')
            return redirect('entreprises:detail', pk=entreprise.pk)
    else:
        form = EntrepriseForm()
    return render(
        request,
        'formulaire.html',
        {
            'form': form,
            'titre': 'Nouvelle entreprise',
            'libelle_bouton': 'Créer',
            'url_annuler': reverse('entreprises:liste'),
        },
    )


def modifier_entreprise(request, pk):
    entreprise = get_object_or_404(Entreprise, pk=pk)
    if request.method == 'POST':
        form = EntrepriseForm(request.POST, instance=entreprise)
        if form.is_valid():
            form.save()
            messages.success(request, f'Entreprise {entreprise.raison_sociale} modifiée.')
            return redirect('entreprises:detail', pk=entreprise.pk)
    else:
        form = EntrepriseForm(instance=entreprise)
    return render(
        request,
        'formulaire.html',
        {
            'form': form,
            'titre': f'Modifier {entreprise.raison_sociale}',
            'libelle_bouton': 'Enregistrer',
            'url_annuler': reverse('entreprises:detail', args=[entreprise.pk]),
        },
    )