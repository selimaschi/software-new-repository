from django.contrib import messages
from django.contrib.messages.views import SuccessMessageMixin
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from EntrepriseApp.mixins import TransporteurRequisMixin

from .forms import OffreForm
from .models import Offre


class OffresDeMonEntrepriseMixin:
    """Un transporteur ne modifie / supprime que SES offres (autrement : 404)."""

    def get_queryset(self):
        return Offre.objects.filter(transporteur=self.request.user.entreprise)


class OffreListView(ListView):
    model = Offre
    template_name = 'offres/liste.html'
    context_object_name = 'offres'

    def get_queryset(self):
        return (
            Offre.objects
            .visibles_par(self.request.user)
            .select_related('expedition', 'transporteur', 'vehicule')
            .order_by('-created_at')
        )


class OffreDetailView(DetailView):
    model = Offre
    template_name = 'offres/detail.html'
    context_object_name = 'offre'

    def get_queryset(self):
        return (
            Offre.objects.visibles_par(self.request.user)
            .select_related('expedition__entreprise', 'transporteur', 'vehicule')
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['peut_supprimer'] = self.object.statut != Offre.Statut.ACCEPTEE
        return context


class OffreDeleteView(TransporteurRequisMixin, OffresDeMonEntrepriseMixin, DeleteView):
    """GET : page de confirmation. POST : suppression réelle."""
    model = Offre
    template_name = 'confirmer_suppression.html'
    success_url = reverse_lazy('offres:liste_cbv')

    def _refus_si_acceptee(self):
        self.object = self.get_object()
        if self.object.statut == Offre.Statut.ACCEPTEE:
            messages.error(self.request, 'Une offre acceptée ne peut pas être supprimée.')
            return redirect('offres:detail_cbv', pk=self.object.pk)
        return None

    def get(self, request, *args, **kwargs):
        return self._refus_si_acceptee() or super().get(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        return self._refus_si_acceptee() or super().post(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        o = self.object
        context.update(
            titre=f"Supprimer l'offre n°{o.pk}",
            objet=str(o),
            consequence='Cette action est définitive.',
            url_annuler='offres:detail_cbv',
            arg_annuler=o.pk,
        )
        return context

    def form_valid(self, form):
        numero = self.object.pk
        response = super().form_valid(form)
        messages.success(self.request, f'Offre n°{numero} supprimée.')
        return response


class OffreCreateView(TransporteurRequisMixin, SuccessMessageMixin, CreateView):
    model = Offre
    form_class = OffreForm
    template_name = 'formulaire.html'
    success_message = 'Offre créée.'

    def get_entreprise_courante(self):
        return self.request.user.entreprise

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['entreprise'] = self.get_entreprise_courante()
        return kwargs

    def form_valid(self, form):
        form.instance.transporteur = self.get_entreprise_courante()  # jamais choisi par le client
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('offres:detail_cbv', args=[self.object.pk])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            titre='Nouvelle offre',
            libelle_bouton='Créer',
            url_annuler=reverse('offres:liste_cbv'),
        )
        return context


class OffreUpdateView(TransporteurRequisMixin, OffresDeMonEntrepriseMixin,
                      SuccessMessageMixin, UpdateView):
    model = Offre
    form_class = OffreForm
    template_name = 'formulaire.html'
    success_message = 'Offre modifiée.'

    def get_success_url(self):
        return reverse('offres:detail_cbv', args=[self.object.pk])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            titre=f"Modifier l'offre n°{self.object.pk}",
            libelle_bouton='Enregistrer',
            url_annuler=reverse('offres:detail_cbv', args=[self.object.pk]),
        )
        return context