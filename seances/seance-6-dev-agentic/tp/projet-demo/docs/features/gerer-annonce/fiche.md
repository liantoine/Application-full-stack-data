# Fiche feature — Modifier et supprimer son annonce

**Statut** : validée
**Auteurs** : Antoine Li
**Date** : 2026-12-18

## 1. Le problème

- Une fois publiée, une annonce ne peut plus être changée depuis le site : une faute dans le
  titre, un tarif qui change ou un objet cassé restent affichés tels quels.
- Un prêteur qui ne veut plus prêter un objet n'a aucun moyen de le retirer : l'annonce reste
  dans la liste et peut toujours être réservée.
- L'API sait déjà modifier et supprimer un objet (séance 4), avec le contrôle du propriétaire
  (séance 5), mais aucun écran ne s'en sert.
- La suppression actuelle efface en cascade toutes les réservations de l'objet, y compris
  celles en cours : un emprunteur verrait sa réservation disparaître sans être prévenu.

## 2. L'hypothèse et la métrique

> *Si les prêteurs peuvent corriger et retirer leurs annonces eux-mêmes, alors la liste reste à
> jour et moins de réservations sont refusées ou annulées parce que l'objet n'est plus prêtable.*

- **Métrique** : part des réservations annulées par le prêteur, avant et après la mise en
  ligne.
- **Métrique secondaire** : nombre d'annonces modifiées au moins une fois par mois.
- Limite : l'application ne garde pas l'historique des modifications, la métrique secondaire
  demanderait un suivi en plus.

## 3. Les utilisateurs concernés

- Prêteur (propriétaire de l'annonce) : corrige ou retire son annonce.
- Emprunteur : ne doit pas perdre une réservation en cours parce que l'annonce disparaît.
- Autres utilisateurs et visiteurs : ne doivent pas pouvoir toucher aux annonces des autres.

## 4. User stories et critères d'acceptation

### US-01 — Modifier son annonce

En tant que prêteur, je veux modifier le titre, la description, le tarif et la disponibilité de
mon annonce afin qu'elle reste exacte.

```text
AC-01.1  Given je suis connecté et je suis le propriétaire de l'annonce
         When  j'ouvre l'annonce
         Then  je vois un lien « Modifier » et un lien « Supprimer »

AC-01.2  Given je suis le propriétaire et j'ouvre « Modifier »
         When  le formulaire s'affiche
         Then  il est prérempli avec le titre, la description, le tarif et la disponibilité actuels

AC-01.3  Given le formulaire de modification
         When  je change le tarif à 9.50 € et décoche « Disponible », puis j'enregistre
         Then  je reviens sur l'annonce, un message confirme la mise à jour, et l'annonce affiche
               9.50 € et « Indisponible »

AC-01.4  Given le formulaire de modification
         When  je vide la description et j'enregistre
         Then  l'annonce affiche « Pas de description. »

AC-01.5  Given le formulaire de modification
         When  j'enregistre un titre de 2 caractères ou un tarif à 0
         Then  la modification est refusée, le formulaire est réaffiché avec le message d'erreur
               et ma saisie, et l'annonce n'a pas changé

AC-01.6  Given je suis connecté mais je ne suis pas le propriétaire
         When  j'ouvre l'annonce, puis l'adresse du formulaire de modification à la main
         Then  je ne vois ni « Modifier » ni « Supprimer », et le formulaire m'est refusé avec un
               message « pas le droit »

AC-01.7  Given je ne suis pas connecté
         When  j'ouvre l'adresse du formulaire de modification
         Then  je suis renvoyé vers la connexion, puis vers le formulaire une fois connecté

AC-01.8  Given une annonce qui n'existe pas
         When  j'ouvre l'adresse de son formulaire de modification
         Then  un message indique que la page n'existe pas
```

### US-02 — Supprimer son annonce

En tant que prêteur, je veux retirer une annonce que je ne prête plus afin qu'elle ne soit plus
proposée.

```text
AC-02.1  Given je suis le propriétaire et l'annonce n'a aucune réservation active
         When  je clique sur « Supprimer »
         Then  une page me demande de confirmer, avec le titre de l'annonce et un lien pour
               revenir sans rien supprimer

AC-02.2  Given la page de confirmation
         When  je confirme
         Then  je reviens sur la liste, un message confirme la suppression, et l'annonce n'est
               plus dans la liste ni accessible par son adresse

AC-02.3  Given l'annonce a une réservation active (en cours ou à venir)
         When  je confirme la suppression
         Then  elle est refusée avec un message qui demande d'annuler ou de clôturer les
               réservations actives d'abord, et l'annonce et la réservation sont toujours là

AC-02.4  Given l'annonce n'a que des réservations annulées ou terminées
         When  je confirme la suppression
         Then  l'annonce est supprimée, avec son historique de réservations et ses avis

AC-02.5  Given je suis connecté mais je ne suis pas le propriétaire
         When  j'envoie une demande de suppression de l'annonce
         Then  elle est refusée avec un message « pas le droit », et l'annonce est toujours là

AC-02.6  Given l'annonce vient d'être supprimée (par exemple dans un autre onglet)
         When  je confirme une seconde fois
         Then  un message indique que la page n'existe pas
```

## 5. Hors périmètre

- Page « Mes annonces » qui regroupe les annonces d'un prêteur.
- Archivage d'une annonce (la retirer de la liste en gardant son historique et ses avis).
- Prévenir les emprunteurs d'une modification (tarif, description).
- Photos de l'objet.
- Historique des modifications.

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données (tables, contraintes, migration) | Aucune migration. Les clés étrangères `ON DELETE CASCADE` (réservations, avis) restent. |
| Modèle métier (règles, où elles sont vérifiées) | Nouvelle règle dans le service des objets : refuser la suppression s'il existe une réservation active. |
| API (routes, codes de statut) | Routes de modification et de suppression déjà là. Nouveau refus de la suppression pour réservation active (conflit métier). |
| Autorisation (qui a le droit de quoi) | Inchangée : seul le propriétaire modifie ou supprime (déjà vérifié dans le service et testé). |
| Frontend (écrans, formulaires) | Liens sur l'annonce, formulaire de modification (celui de création, réutilisé), page de confirmation, messages après modification et suppression. Client API : modifier et supprimer un objet. |
| Prérequis absents de l'existant | Le client API du frontend n'a ni modification ni suppression d'objet. La matrice d'autorisation attend aujourd'hui une suppression réussie sur un objet qui a une réservation active : elle devra changer. |

### 6.2. Risques

- Perte de données : supprimer une annonce efface ses réservations passées et ses avis
  (cascade). Accepté pour le MVP (voir section 7), l'archivage est la vraie solution.
- Concurrence : une réservation créée entre la vérification et la suppression serait effacée
  avec l'annonce. Fenêtre très courte, accepté.
- Formulaire : une case non cochée n'est pas envoyée par le navigateur. Sans traitement, la
  modification ne pourrait jamais rendre un objet indisponible.
- Une suppression par un simple lien (GET) pourrait être déclenchée par un robot ou un lien
  piégé : elle doit passer par un formulaire envoyé (POST).

### 6.3. Taille estimée

M : une règle et ses tests côté backend, trois écrans et leurs tests côté frontend.

## 7. Options et compromis

| Question | Option A | Option B | Décision et raison |
|---|---|---|---|
| Réservation active au moment de la suppression | Refuser | Annuler les réservations puis supprimer | A. L'emprunteur garde sa réservation ; le prêteur l'annule lui-même s'il le veut, l'action reste visible. |
| Historique et avis d'une annonce supprimée | Supprimés avec elle (cascade actuelle) | Archivage (annonce masquée, historique gardé) | A pour le MVP : pas de migration. B en V2. |
| Confirmation de la suppression | Page de confirmation | Boîte de dialogue JavaScript | A. Le frontend n'a pas de JavaScript, et une page marche partout. |
| Formulaire de modification | Réutiliser celui de création | Nouveau gabarit | A. Mêmes champs, mêmes règles ; seuls le titre, l'adresse et le bouton changent. |
| Champs envoyés à la modification | Tous les champs du formulaire | Seulement ceux qui ont changé | A. Plus simple, et la case « Disponible » doit être envoyée même décochée. |

## 8. MVP et itérations suivantes

- **MVP** : US-01, US-02.
- **V2** : archivage au lieu de la suppression, page « Mes annonces ».
- **Plus tard / backlog** : prévenir les emprunteurs, photos, historique des modifications.

## 9. Questions ouvertes

- Faut-il interdire de passer une annonce en « Indisponible » quand elle a des réservations à
  venir ? Aujourd'hui ça bloque seulement les nouvelles réservations.
- Faut-il garder les avis d'une annonce supprimée sur le profil du prêteur ? Il n'y a pas de
  profil pour l'instant.
