from django import forms
from django.contrib.auth.forms import UserChangeForm, UserCreationForm
from django.db.models import Q

from .models import Entreprise, Utilisateur


class UtilisateurCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = Utilisateur
        fields = ('username', 'email', 'role')


class InscriptionForm(UserCreationForm):
    """Inscription publique : role, is_staff et is_superuser ne sont JAMAIS exposés."""

    class Meta(UserCreationForm.Meta):
        model = Utilisateur
        fields = ('username', 'email', 'telephone')


class UtilisateurChangeForm(UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model = Utilisateur
        fields = '__all__'


class EntrepriseForm(forms.ModelForm):
    class Meta:
        model = Entreprise
        fields = ['raison_sociale', 'matricule_fiscal', 'type_entreprise', 'adresse', 'utilisateur']
        widgets = {'adresse': forms.Textarea(attrs={'rows': 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Un utilisateur ne peut avoir qu'une seule entreprise (OneToOne)
        libres = Q(entreprise__isnull=True)
        if self.instance.pk:
            libres |= Q(pk=self.instance.utilisateur_id)
        self.fields['utilisateur'].queryset = Utilisateur.objects.filter(libres)


class MonEntrepriseForm(forms.ModelForm):
    """Création / modification de SON entreprise : le propriétaire n'est jamais saisi."""

    class Meta:
        model = Entreprise
        fields = ['raison_sociale', 'matricule_fiscal', 'type_entreprise', 'adresse']
        widgets = {'adresse': forms.Textarea(attrs={'rows': 3})}
