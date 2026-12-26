from django.contrib import messages
from django.contrib.messages.views import SuccessMessageMixin
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from EntrepriseApp.mixins import ChargeurRequisMixin

from .forms import ExpeditionForm
from .models import Expedition

STATUTS_SUPPRIMABLES = (Expedition.Statut.PUBLIEE, Expedition.Statut.ANNULEE)


class ExpeditionsDeMonEntrepriseMixin:
    """Un chargeur ne touche qu'à ses propres expéditions (autrement : 404)."""

    def get_queryset(self):
        return Expedition.objects.filter(entreprise=self.request.user.entreprise)


class ExpeditionListView(ListView):
    model = Expedition
    template_name = 'expeditions/liste.html'
    context_object_name = 'expeditions'

    def get_queryset(self):
        return (
            Expedition.objects
            .filter(statut=Expedition.Statut.PUBLIEE)
            .select_related('entreprise')
            .order_by('-created_at')
        )


class ExpeditionDetailView(DetailView):
    model = Expedition
    template_name = 'expeditions/detail.html'
    context_object_name = 'expedition'
    slug_field = 'reference'
    slug_url_kwarg = 'reference'

    def get_queryset(self):
        return Expedition.objects.select_related('entreprise')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        expedition = self.object
        context['offres'] = (
            expedition.offres
            .visibles_par(self.request.user)
            .select_related('transporteur', 'vehicule')
            .order_by('-date_proposition', '-created_at')
        )
        context['peut_supprimer'] = expedition.statut in STATUTS_SUPPRIMABLES
        return context


class ExpeditionDeleteView(ChargeurRequisMixin, ExpeditionsDeMonEntrepriseMixin, DeleteView):
    """GET : page de confirmation. POST : suppression réelle."""
    model = Expedition
    template_name = 'confirmer_suppression.html'
    slug_field = 'reference'
    slug_url_kwarg = 'reference'
    success_url = reverse_lazy('expeditions:liste_cbv')

    def _refus_si_non_supprimable(self):
        self.object = self.get_object()
        if self.object.statut not in STATUTS_SUPPRIMABLES:
            messages.error(
                self.request,
                f"L'expédition {self.object.reference} est « {self.object.get_statut_display()} » : "
                "seules les expéditions publiées ou annulées peuvent être supprimées.",
            )
            return redirect('expeditions:detail_cbv', reference=self.object.reference)
        return None

    def get(self, request, *args, **kwargs):
        return self._refus_si_non_supprimable() or super().get(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        return self._refus_si_non_supprimable() or super().post(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        e = self.object
        context.update(
            titre=f"Supprimer l'expédition {e.reference}",
            objet=f'{e.reference} — {e.ville_depart} → {e.ville_arrivee}',
            consequence=f'{e.offres.count()} offre(s) liée(s) seront également supprimée(s).',
            url_annuler='expeditions:detail_cbv',
            arg_annuler=e.reference,
        )
        return context

    def form_valid(self, form):
        reference = self.object.reference
        response = super().form_valid(form)
        messages.success(self.request, f'Expédition {reference} supprimée.')
        return response


class ExpeditionCreateView(ChargeurRequisMixin, SuccessMessageMixin, CreateView):
    model = Expedition
    form_class = ExpeditionForm
    template_name = 'formulaire.html'
    success_message = 'Expédition créée.'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['entreprise'] = self.request.user.entreprise
        return kwargs

    def form_valid(self, form):
        form.instance.entreprise = self.request.user.entreprise  # jamais choisi par le client
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('expeditions:detail_cbv', args=[self.object.reference])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            titre='Nouvelle expédition',
            libelle_bouton='Créer',
            url_annuler=reverse('expeditions:liste_cbv'),
        )
        return context


class ExpeditionUpdateView(ChargeurRequisMixin, ExpeditionsDeMonEntrepriseMixin,
                           SuccessMessageMixin, UpdateView):
    model = Expedition
    form_class = ExpeditionForm
    template_name = 'formulaire.html'
    slug_field = 'reference'
    slug_url_kwarg = 'reference'
    success_message = 'Expédition modifiée.'

    def get_success_url(self):
        return reverse('expeditions:detail_cbv', args=[self.object.reference])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            titre=f"Modifier l'expédition {self.object.reference}",
            libelle_bouton='Enregistrer',
            url_annuler=reverse('expeditions:detail_cbv', args=[self.object.reference]),
        )
        return context