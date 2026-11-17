from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Count
from django.urls import reverse
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from .forms import EntrepriseForm
from .models import Entreprise


class EntrepriseListView(ListView):
    model = Entreprise
    template_name = 'entreprises/liste.html'
    context_object_name = 'entreprises'

    def get_queryset(self):
        return (
            Entreprise.objects
            .select_related('utilisateur')
            .annotate(
                nb_vehicules=Count('vehicules', distinct=True),
                nb_expeditions=Count('expeditions', distinct=True),
            )
            .order_by('raison_sociale')
        )


class EntrepriseDetailView(DetailView):
    model = Entreprise
    template_name = 'entreprises/detail.html'
    context_object_name = 'entreprise'

    def get_queryset(self):
        return Entreprise.objects.select_related('utilisateur')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        entreprise = self.object
        context['vehicules'] = entreprise.vehicules.order_by('immatriculation')
        context['expeditions'] = entreprise.expeditions.order_by('-created_at')
        return context


class EntrepriseCreateView(SuccessMessageMixin, CreateView):
    model = Entreprise
    form_class = EntrepriseForm
    template_name = 'formulaire.html'
    success_message = 'Entreprise créée.'

    def get_success_url(self):
        return reverse('entreprises:detail_cbv', args=[self.object.pk])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            titre='Nouvelle entreprise',
            libelle_bouton='Créer',
            url_annuler=reverse('entreprises:liste_cbv'),
        )
        return context


class EntrepriseUpdateView(SuccessMessageMixin, UpdateView):
    model = Entreprise
    form_class = EntrepriseForm
    template_name = 'formulaire.html'
    success_message = 'Entreprise modifiée.'

    def get_success_url(self):
        return reverse('entreprises:detail_cbv', args=[self.object.pk])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            titre=f'Modifier {self.object.raison_sociale}',
            libelle_bouton='Enregistrer',
            url_annuler=reverse('entreprises:detail_cbv', args=[self.object.pk]),
        )
        return context