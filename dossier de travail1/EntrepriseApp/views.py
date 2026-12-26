from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .forms import MonEntrepriseForm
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


@login_required
def creer_entreprise(request):
    if hasattr(request.user, 'entreprise'):
        messages.info(request, 'Vous avez déjà une entreprise.')
        return redirect('entreprises:detail', pk=request.user.entreprise.pk)
    if request.method == 'POST':
        form = MonEntrepriseForm(request.POST)
        if form.is_valid():
            entreprise = form.save(commit=False)
            entreprise.utilisateur = request.user  # fixé côté serveur
            entreprise.save()
            messages.success(request, f'Entreprise {entreprise.raison_sociale} créée.')
            return redirect('entreprises:detail', pk=entreprise.pk)
    else:
        form = MonEntrepriseForm()
    return render(
        request,
        'formulaire.html',
        {
            'form': form,
            'titre': 'Créer mon entreprise',
            'libelle_bouton': 'Créer',
            'url_annuler': reverse('entreprises:liste'),
        },
    )


@login_required
def modifier_entreprise(request, pk):
    # Seule l'entreprise de l'utilisateur connecté est accessible (sinon 404)
    entreprise = get_object_or_404(Entreprise, pk=pk, utilisateur=request.user)
    if request.method == 'POST':
        form = MonEntrepriseForm(request.POST, instance=entreprise)
        if form.is_valid():
            form.save()
            messages.success(request, f'Entreprise {entreprise.raison_sociale} modifiée.')
            return redirect('entreprises:detail', pk=entreprise.pk)
    else:
        form = MonEntrepriseForm(instance=entreprise)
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
