from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Count
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from .forms import InscriptionForm, MonEntrepriseForm
from .models import Entreprise


class InscriptionView(CreateView):
    form_class = InscriptionForm
    template_name = 'registration/inscription.html'
    success_url = reverse_lazy('entreprises:ajouter')

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('expeditions:liste')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        response = super().form_valid(form)  # crée l'utilisateur (self.object)
        login(self.request, self.object)     # ouvre directement sa session
        return response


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


class EntrepriseCreateView(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    """Création de l'entreprise de l'utilisateur connecté (relation 1-1)."""
    model = Entreprise
    form_class = MonEntrepriseForm
    template_name = 'formulaire.html'
    success_message = 'Entreprise créée.'

    def dispatch(self, request, *args, **kwargs):
        # Déjà une entreprise : on ne peut pas en créer une deuxième (OneToOne)
        if request.user.is_authenticated and hasattr(request.user, 'entreprise'):
            return redirect('entreprises:detail_cbv', pk=request.user.entreprise.pk)
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        # utilisateur : jamais choisi par le client
        form.instance.utilisateur = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('expeditions:liste')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            titre='Créer mon entreprise',
            libelle_bouton='Créer',
            url_annuler=reverse('expeditions:liste'),
        )
        return context


class EntrepriseUpdateView(LoginRequiredMixin, SuccessMessageMixin, UpdateView):
    """Un utilisateur ne peut modifier que SON entreprise."""
    model = Entreprise
    form_class = MonEntrepriseForm
    template_name = 'formulaire.html'
    success_message = 'Entreprise modifiée.'

    def get_queryset(self):
        return Entreprise.objects.filter(utilisateur=self.request.user)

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
