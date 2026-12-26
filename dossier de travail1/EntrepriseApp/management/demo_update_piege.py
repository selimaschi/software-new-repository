from ExpeditionAPP.models import Expedition
from OffreAPP.models import Offre

expedition_1 = Expedition.objects.get(reference='EXP-26-00001')
print("Statut expédition :", expedition_1.statut)
for o in Offre.objects.filter(expedition=expedition_1):
    print(o.id, o.transporteur.raison_sociale, o.statut)

offre_id = Offre.objects.filter(expedition=expedition_1).order_by('id').first().pk
Offre.objects.filter(pk=offre_id).update(statut='acceptee')

expedition_1.refresh_from_db()
print("Statut expédition :", expedition_1.statut)
for o in Offre.objects.filter(expedition=expedition_1):
    print(o.id, o.transporteur.raison_sociale, o.statut)

expedition_2 = Expedition.objects.get(reference='EXP-26-00002')
offre_2 = Offre.objects.filter(expedition=expedition_2).order_by('id').first()
print("Avant — expédition :", expedition_2.statut, "| offre :", offre_2.statut)
offre_2.statut = 'acceptee'
offre_2.full_clean()
offre_2.save()
expedition_2.refresh_from_db()
print("Après — expédition :", expedition_2.statut)
for o in Offre.objects.filter(expedition=expedition_2):
    print(o.id, o.statut)