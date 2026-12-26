from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.utils.html import format_html

from OffreAPP.models import Offre

from .models import Expedition


class EnRetardFilter(admin.SimpleListFilter):
    title = 'en retard'
    parameter_name = 'en_retard'

    def lookups(self, request, model_admin):
        return [('oui', 'Oui'), ('non', 'Non')]

    def queryset(self, request, queryset):
        if self.value() == 'oui':
            return queryset.filter(statut='publiee', date_souhaitee__lt=timezone.now().date())
        if self.value() == 'non':
            return queryset.exclude(statut='publiee', date_souhaitee__lt=timezone.now().date())
        return queryset


@admin.action(description='Clôturer les expéditions sélectionnées')
def cloturer_expeditions(modeladmin, request, queryset):
    traitees = 0
    ignorees = 0
    en_erreur = 0
    for expedition in queryset:
        if expedition.statut != Expedition.Statut.EN_COURS:
            ignorees += 1
            continue
        expedition.statut = Expedition.Statut.LIVREE
        try:
            expedition.full_clean()
            expedition.save()
        except ValidationError as erreur:
            en_erreur += 1
            modeladmin.message_user(
                request,
                f'{expedition.reference} : {" ".join(erreur.messages)}',
                messages.ERROR,
            )
            continue
        traitees += 1
    modeladmin.message_user(
        request,
        f'{traitees} expédition(s) clôturée(s), {ignorees} ignorée(s) (statut différent de « en cours »), {en_erreur} en erreur.',
        messages.SUCCESS if traitees else messages.WARNING,
    )


class OffreInline(admin.StackedInline):
    model = Offre
    fk_name = 'expedition'
    extra = 0
    can_delete = False
    show_change_link = True
    fields = ('transporteur', 'vehicule', 'prix', 'delai_jours', 'statut')
    readonly_fields = ('transporteur', 'vehicule', 'prix', 'delai_jours', 'statut')

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Expedition)
class ExpeditionAdmin(admin.ModelAdmin):
    list_display = ('reference', 'entreprise', 'ville_depart', 'ville_arrivee', 'statut', 'statut_colore', 'date_souhaitee')
    list_filter = ('statut', 'ville_depart', EnRetardFilter)
    search_fields = ('reference', 'entreprise__raison_sociale')
    list_editable = ('statut',)
    ordering = ('-created_at',)
    date_hierarchy = 'date_souhaitee'
    list_per_page = 25
    list_select_related = ('entreprise',)
    autocomplete_fields = ('entreprise',)
    readonly_fields = ('reference', 'statut_colore', 'created_at', 'updated_at')
    actions = [cloturer_expeditions]
    inlines = [OffreInline]
    fieldsets = (
        ('Identification', {'fields': ('reference', 'entreprise')}),
        ('Trajet et marchandise', {
            'fields': ('ville_depart', 'ville_arrivee', 'date_souhaitee', 'poids_kg', 'description'),
        }),
        ('Suivi', {'fields': ('statut', 'statut_colore', 'created_at', 'updated_at')}),
    )

    @admin.display(description='Statut visuel', ordering='statut')
    def statut_colore(self, obj):
        couleurs = {
            'publiee': '#F0AD4E',
            'attribuee': '#5BC0DE',
            'en_cours': '#337AB7',
            'livree': '#5CB85C',
            'annulee': '#777777',
        }
        return format_html(
            '<span style="color:white;background:{};padding:3px 8px;border-radius:4px;">{}</span>',
            couleurs.get(obj.statut, '#999'),
            obj.get_statut_display(),
        )
