from django.contrib import messages
from django.contrib.messages.views import SuccessMessageMixin
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from OffreAPP.models import Offre

from .forms import VehiculeForm
from .models import Vehicule


def _a_offre_acceptee(vehicule):
    return vehicule.offres.filter(statut=Offre.Statut.ACCEPTEE).exists()


class VehiculeListView(ListView):
    model = Vehicule
    template_name = 'vehicules/liste.html'
    context_object_name = 'vehicules'

    def get_queryset(self):
        return Vehicule.objects.select_related('entreprise').order_by('immatriculation')


class VehiculeDetailView(DetailView):
    model = Vehicule
    template_name = 'vehicules/detail.html'
    context_object_name = 'vehicule'

    def get_queryset(self):
        return Vehicule.objects.select_related('entreprise')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        vehicule = self.object
        context['offres'] = (
            vehicule.offres
            .select_related('expedition', 'transporteur')
            .order_by('-date_proposition', '-created_at')
        )
        context['peut_supprimer'] = not _a_offre_acceptee(vehicule)
        return context


class VehiculeDeleteView(DeleteView):
    """GET : page de confirmation. POST : suppression réelle."""
    model = Vehicule
    template_name = 'confirmer_suppression.html'
    success_url = reverse_lazy('vehicules:liste_cbv')

    def dispatch(self, request, *args, **kwargs):
        self.object = self.get_object()
        if _a_offre_acceptee(self.object):
            messages.error(
                request,
                f'Le véhicule {self.object.immatriculation} est lié à une offre acceptée : suppression refusée.',
            )
            return redirect('vehicules:detail_cbv', pk=self.object.pk)
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        v = self.object
        context.update(
            titre=f'Supprimer le véhicule {v.immatriculation}',
            objet=str(v),
            consequence=f'{v.offres.count()} offre(s) liée(s) seront également supprimée(s).',
            url_annuler='vehicules:detail_cbv',
            arg_annuler=v.pk,
        )
        return context

    def form_valid(self, form):
        immatriculation = self.object.immatriculation
        response = super().form_valid(form)
        messages.success(self.request, f'Véhicule {immatriculation} supprimé.')
        return response


class VehiculeCreateView(SuccessMessageMixin, CreateView):
    model = Vehicule
    form_class = VehiculeForm
    template_name = 'formulaire.html'
    success_message = 'Véhicule créé.'

    def get_success_url(self):
        return reverse('vehicules:detail_cbv', args=[self.object.pk])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            titre='Nouveau véhicule',
            libelle_bouton='Créer',
            url_annuler=reverse('vehicules:liste_cbv'),
        )
        return context


class VehiculeUpdateView(SuccessMessageMixin, UpdateView):
    model = Vehicule
    form_class = VehiculeForm
    template_name = 'formulaire.html'
    success_message = 'Véhicule modifié.'

    def get_success_url(self):
        return reverse('vehicules:detail_cbv', args=[self.object.pk])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            titre=f'Modifier le véhicule {self.object.immatriculation}',
            libelle_bouton='Enregistrer',
            url_annuler=reverse('vehicules:detail_cbv', args=[self.object.pk]),
        )
        return context