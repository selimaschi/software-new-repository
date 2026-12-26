# Rapport — Authentification vs Autorisation (TransConnect)

**Authentification** : répondre à la question *« qui es-tu ? »*. Dans le projet, c'est le rôle de
`LoginView`, de `login()` et de `LoginRequiredMixin` / `@login_required` : Django vérifie le mot de passe,
stocke l'identifiant dans la session, puis remplit `request.user` à chaque requête.

**Autorisation** : répondre à la question *« as-tu le droit de faire ceci sur cet objet ? »*.
Elle ne découle pas de l'authentification.

## Ce que j'ai constaté (section VII)

Après avoir ajouté `LoginRequiredMixin` partout, j'ai créé deux comptes transporteurs A et B. Connecté en A,
j'ai ouvert `/vehicules/cbv/<pk du véhicule de B>/modifier/` puis `/supprimer/` : la modification et la
suppression ont réussi. A était bien authentifié, mais personne ne vérifiait à qui appartenait le véhicule :
`UpdateView` et `DeleteView` chargeaient l'objet avec `Vehicule.objects.all()` puis `pk=...`.

## Correction

- Le queryset de départ est restreint à l'entreprise connectée
  (`Vehicule.objects.filter(entreprise=request.user.entreprise)`, via `VehiculesDeMonEntrepriseMixin`).
  Le véhicule d'un autre devient introuvable : **404 plutôt que 403**, pour ne pas confirmer son existence.
- Même principe pour les expéditions (`ExpeditionsDeMonEntrepriseMixin`) et les offres
  (`OffresDeMonEntrepriseMixin`).
- `TransporteurRequisMixin` / `ChargeurRequisMixin` (`UserPassesTestMixin`) vérifient le **type** d'entreprise
  (403 sinon) : un chargeur ne peut pas proposer d'offre, un transporteur ne peut pas publier d'expédition.
- Tout ce qui touche à l'appartenance (`entreprise`, `transporteur`, `utilisateur`) est décidé **côté serveur**
  à partir de `request.user`, jamais à partir d'un champ de formulaire ou d'un paramètre d'URL
  (suppression de `entreprise_id`, retrait des champs `entreprise` / `transporteur` des formulaires).

## Où se fait le contrôle (MVT)

Le contrôle d'accès est dans la **vue** (mixin / décorateur). Masquer un bouton dans le template
(`{% if user.is_authenticated %}`) n'améliore que l'affichage : l'URL reste accessible à qui la tape.

## Ordre d'héritage

`LoginRequiredMixin` (et mes mixins) sont placés **à gauche** de la vue générique : Python résout les méthodes
de gauche à droite, donc `dispatch()` du mixin vérifie la connexion avant que `UpdateView` / `DeleteView`
ne traite la requête.
