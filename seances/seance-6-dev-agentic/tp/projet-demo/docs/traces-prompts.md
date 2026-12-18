# Traces de prompts

Les prompts que j'ai donnés à l'agent pour chaque feature, recopiés tels quels (fautes
comprises), avec les questions qu'il m'a posées et ce qui a été refait. Les échanges sans
rapport avec les features (lancer le site, questions sur le cours) sont retirés. L'analyse est
dans [retour-experience.md](retour-experience.md).

## Avis (séance 6, 2026-11-27, PR #1)

1. « lis le suivi, ensuite pull le repo du prof sur le miens et fait la séance 6 que je n'ai pas
   faite je crois. »

   Un seul prompt pour toute la séance. L'agent a enchaîné : récupération des commits du prof,
   `AGENTS.md`, skill `fiche-feature`, agents `planificateur` et `relecteur`, fiche, plan,
   5 étapes d'implémentation, revue, recette. Il a repris les décisions MVP proposées dans le
   sujet du TP (clôture par le prêteur, note de 1 à 5, un avis par réservation) sans me les
   soumettre. La fiche et le plan sont marqués « validés » alors que je ne les ai pas relus
   avant le code.

2. « Peux tu me dire se qu'il reste à faire stp » puis « Et là ? »

   L'agent signale qu'il a fait la revue lui-même, dans la conversation où il avait écrit le
   code, alors que le TP demande une session neuve. Je ne l'ai pas refaite à ce moment-là ;
   elle a été refaite le 2026-12-18 (voir [features/avis/review.md](features/avis/review.md)).

## Liste V1 (2026-12-01, commits directs sur `main`)

1. « J'aimerai savoir se qu'il reste à faire ? Peut être rendre le site plus pratique etc...
   Donc j'aimerai maintenant faire des petits commits »

   L'agent propose quatre étapes : recherche, filtre « disponibles », message sans résultat,
   pagination. Il prévoit une branche par étape.

2. « Attend attend, je ne veux pas ajouter de branche ou quoi. Je veux seulement que lorsqu'on
   travaille on fasse les choses étape par étape et qu'on commit entre chaque étape [...]
   1 branche. Et les commentaires des commits doivent être consis et clair »

   Itération sur la méthode. L'agent a appliqué la consigne à la lettre : tout sur `main`, sans
   fiche, sans plan, sans PR. Il ne m'a pas rappelé que l'évaluation demande le flow de la
   séance 6 pour chaque feature. Je m'en suis rendu compte le 2026-12-11 en relisant
   `PRESENTATION.md`.

3. « c'est parti pour l'étape 1 », « Go faire l'étape 2 », « Fait l'étape 3 et push direct »,
   « fait l'étapa 4 et push »

   Une étape par prompt, testée avec curl, pas de test automatique.

## Rattrapage de la liste (2026-12-11)

1. « J'aimerai que tu me fasses donc la documentation des features ajouté actuelle stp [...]
   Fait bien comme le suivi, pas trop ia, bien écrit »

   Fiche et plan de la liste écrits après coup. En les écrivant, l'agent relève trois défauts
   de la V1 : aucun test de `q` et `disponible` côté API, `%` et `_` non échappés dans le
   `ILIKE`, `/items?page=abc` qui renvoie du JSON brut.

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

2. « Prend les meilleur décision pour le meilleur site possible stp, un truc réaliste et commit
   le »

   Les décisions de la section 7 de la fiche (404 plutôt que 403 pour un tiers, tri, filtre)
   ont été prises par l'agent. Fiche commitée sans autre relecture.

3. « Fait tous stp, regarde les règles dans le suivi [...] il est normalement écrit que tu dois
   bien faire les étape une par une comme le prof l'a dit [...] Là pour l'instant finis se
   qu'on avait commencé et commit le. »

   Plan écrit puis appliqué dans la foulée, un commit par étape. Je n'ai pas relu le plan avant
   le code. Écarts trouvés en cours de route et reportés dans le plan (collision de paramètre
   `statut`, test fragile, message échappé par Jinja).

4. « Vazy tu peux tout faire stp. »

   Push, PR, revue par un agent à contexte vierge, corrections, merge. Prompt donné au
   relecteur en plus de sa checklist : chercher tout chemin par lequel un tiers apprendrait
   qui emprunte quoi, vérifier que la page d'une annonce garde ses boutons, ne signaler que des
   défauts vérifiés dans le code. Il a trouvé une fuite que l'agent qui avait codé n'avait pas
   vue (`avis_laisse` visible des tiers).

## Liste V2 (2026-12-18, PR #3)

1. « Ok vazy fait se qui doit être fait je te fais confiance. »

   Cette fois la feature repasse par le flow : US-04 ajoutée à la fiche, plan V2 écrit avant le
   code, branche `feature/liste-v2`, un commit par étape, « casser la règle » sur
   l'échappement. La recette a trouvé une erreur 500 qui n'était pas dans le plan (numéro de
   page très grand), ajoutée comme étape 5. Revue par un agent à contexte vierge, voir
   [features/liste/review.md](features/liste/review.md).

   Dans la même session, relecture à contexte vierge de la PR #1 (avis), trois semaines après
   sa fusion. Prompt : relire le diff de la PR avec la checklist du relecteur, et pour chaque
   défaut dire s'il est encore présent sur `main`. Deux défauts encore présents, corrigés dans
   la PR #4.
