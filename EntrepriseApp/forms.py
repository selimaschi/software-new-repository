from django import forms
from django.contrib.auth.forms import UserChangeForm, UserCreationForm
from django.db.models import Q

from .models import Entreprise, Utilisateur


class UtilisateurCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = Utilisateur
        fields = ('username', 'email', 'role')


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

class InscriptionForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = Utilisateur
        fields = ('username', 'email', 'telephone')