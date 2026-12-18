# Traces de prompts

Les échanges avec l'agent qui ont orienté chaque feature : demandes, questions posées par
l'agent, itérations. Les échanges courants (lancer le site, commiter, pousser) sont retirés.
L'analyse est dans [retour-experience.md](retour-experience.md).

## Avis (séance 6, 2026-11-27, PR #1)

Déroulé du TP de la séance 6 : `AGENTS.md`, skill `fiche-feature`, agents `planificateur` et
`relecteur`, puis fiche, plan, 5 étapes d'implémentation, revue et recette.

- **Fiche** : décisions MVP reprises du sujet du TP (clôture par le prêteur, note de 1 à 5 avec
  commentaire optionnel, un avis par réservation, non modifiable). L'agent a relevé un
  prérequis absent : aucune route ne permettait de passer une réservation à « terminée ». Il
  a été ajouté comme première étape du plan.
- **Implémentation** : fichiers ajoutés en cours de route (propriété `Avis.auteur`, fixture
  `pret_termine`, `deps.py`) reportés dans le plan.
- **Revue** : faite dans la même conversation que le code. L'agent l'a signalé lui-même, le TP
  demandant une session neuve. Relecture à contexte vierge refaite le 2026-12-18 (voir
  [features/avis/review.md](features/avis/review.md)).

## Liste V1 (2026-12-01, commits directs sur `main`)

1. « J'aimerai savoir se qu'il reste à faire ? Peut être rendre le site plus pratique etc...
   Donc j'aimerai maintenant faire des petits commits »

   L'agent propose quatre étapes : recherche, filtre « disponibles », message sans résultat,
   pagination. Il prévoit une branche par étape.

2. « Je veux seulement que lorsqu'on travaille on fasse les choses étape par étape et qu'on
   commit entre chaque étape [...] 1 branche. Et les commentaires des commits doivent être
   consis et clair »

   Itération sur la méthode. L'agent a appliqué la consigne à la lettre : tout sur `main`, sans
   fiche, sans plan, sans PR. Il ne m'a pas rappelé que l'évaluation demande le flow de la
   séance 6 pour chaque feature. Je m'en suis rendu compte le 2026-12-11 en relisant
   `PRESENTATION.md`.

3. Une étape par prompt, testée avec curl, pas de test automatique.

## Rattrapage de la liste (2026-12-11)

Fiche et plan de la liste écrits après coup. En les écrivant, l'agent relève trois défauts de
la V1 : aucun test de `q` et `disponible` côté API, `%` et `_` non échappés dans le `ILIKE`,
`/items?page=abc` qui renvoie du JSON brut. Ils deviennent la V2.

## Mes réservations (2026-12-11 et 2026-12-18, PR #2)

1. « Je suis solo. Ok go faire une nouvelle feature avec la nouvelle façon de travailler stp. »

   Le skill `fiche-feature` pose ses questions en deux séries. Première série : quelle feature
   (j'ai choisi Mes réservations parmi trois), quel besoin (emprunts et prêts, deux sections),
   quelles réservations (toutes, avec un filtre), actions depuis la page (oui, celles qui
   existent déjà).

   Deuxième série, après lecture du code : l'agent a trouvé que n'importe quel utilisateur
   connecté pouvait lister toutes les réservations (qui emprunte quoi, et quand) et ouvrir le
   détail de n'importe laquelle. Questions : corriger dans cette feature (oui), ce que voit un
   tiers sur une annonce (les créneaux sans l'emprunteur), fermer le détail aussi (oui), ce qui
   reste hors périmètre.

2. Plan, puis implémentation étape par étape, un commit par étape. Écarts trouvés en cours de
   route et reportés dans le plan : collision du paramètre `statut`, test fragile, message
   échappé par Jinja.

3. Revue par un agent à contexte vierge. Prompt donné au relecteur en plus de sa checklist :
   chercher tout chemin par lequel un tiers apprendrait qui emprunte quoi, vérifier que la page
   d'une annonce garde ses boutons, ne signaler que des défauts vérifiés dans le code. Il a
   trouvé une fuite que l'agent qui avait codé n'avait pas vue (`avis_laisse` visible des
   tiers).

## Liste V2 (2026-12-18, PR #3)

1. US-04 ajoutée à la fiche, plan V2 écrit avant le code, branche `feature/liste-v2`, un commit
   par étape, « casser la règle » sur l'échappement.

2. La recette a trouvé une erreur 500 qui n'était pas dans le plan (numéro de page très grand),
   ajoutée comme étape 5.

3. Revue par un agent à contexte vierge. Prompt en plus de la checklist : vérifier
   l'échappement de `%`, `_` et `\`, la lecture tolérante de `page` et `disponible`, la gestion
   du 422, les bornes, et raisonner sur « casser la règle » pour chaque test. Voir
   [features/liste/review.md](features/liste/review.md).

## Modifier et supprimer son annonce (2026-12-18, PR #8)

1. Fiche avec le skill `fiche-feature`. En lisant le code, l'agent relève que la suppression
   d'un objet efface en cascade ses réservations, y compris celles en cours : la fiche ajoute
   un refus de suppression tant qu'une réservation est active.
2. Plan en trois étapes (règle backend, modification, suppression), un commit par étape.
3. Recette avec deux comptes (propriétaire et tiers) : conforme.
4. Revue par un agent à contexte vierge. Prompt en plus de la checklist : ordre des contrôles
   de la suppression, pas de suppression par GET, case décochée, formulaire de création
   réutilisé, cas 401/403/404 des quatre routes, cohérence du faux `api_client` avec la vraie
   API. Défaut trouvé : l'ordre des refus (voir
   [features/gerer-annonce/review.md](features/gerer-annonce/review.md)).

## Relecture de la PR #1 (2026-12-18, PR #4)

Relecture à contexte vierge de la feature avis, trois semaines après sa fusion. Prompt : relire
le diff de la PR avec la checklist du relecteur, et pour chaque défaut dire s'il est encore
présent sur `main`. Deux défauts encore présents, corrigés dans la PR #4.
