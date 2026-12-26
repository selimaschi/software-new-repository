from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.db.models import Count

from VehiculeAPP.models import Vehicule

from .forms import UtilisateurChangeForm, UtilisateurCreationForm
from .models import Entreprise, Utilisateur


class VehiculeInline(admin.TabularInline):
    model = Vehicule
    extra = 0
    fields = ('immatriculation', 'type_vehicule', 'capacite_kg', 'disponible')


@admin.register(Utilisateur)
class UtilisateurAdmin(UserAdmin):
    form = UtilisateurChangeForm
    add_form = UtilisateurCreationForm
    list_display = ('user_id', 'username', 'email', 'role', 'is_active', 'date_joined')
    list_filter = ('role', 'is_active', 'is_staff')
    search_fields = ('user_id', 'username', 'email', 'first_name', 'last_name')
    list_editable = ('is_active',)
    ordering = ('-date_joined',)
    date_hierarchy = 'date_joined'
    list_per_page = 25
    readonly_fields = ('user_id', 'last_login', 'date_joined', 'created_at', 'updated_at')
    fieldsets = (
        ('Identité', {'fields': ('user_id', 'username', 'password')}),
        ('Informations personnelles', {'fields': ('first_name', 'last_name', 'email', 'telephone')}),
        ('Rôle et permissions', {
            'fields': ('role', 'is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions'),
        }),
        ('Suivi', {'fields': ('last_login', 'date_joined', 'created_at', 'updated_at')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'email', 'role', 'password1', 'password2'),
        }),
    )


@admin.register(Entreprise)
class EntrepriseAdmin(admin.ModelAdmin):
    list_display = ('raison_sociale', 'matricule_fiscal', 'type_entreprise', 'utilisateur', 'nb_vehicules', 'created_at')
    list_filter = ('type_entreprise',)
    search_fields = ('raison_sociale', 'matricule_fiscal')
    ordering = ('raison_sociale',)
    date_hierarchy = 'created_at'
    list_per_page = 25
    autocomplete_fields = ('utilisateur',)
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('Identification', {'fields': ('raison_sociale', 'matricule_fiscal', 'type_entreprise')}),
        ('Coordonnées', {'fields': ('adresse', 'utilisateur')}),
        ('Suivi', {'fields': ('created_at', 'updated_at')}),
    )
    inlines = [VehiculeInline]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_nb_vehicules=Count('vehicules'))

    @admin.display(description='Véhicules', ordering='_nb_vehicules')
    def nb_vehicules(self, obj):
        return obj._nb_vehicules
