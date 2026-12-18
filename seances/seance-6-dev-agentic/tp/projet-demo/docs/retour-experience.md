# Retour d'expérience sur l'agent

Bilan des trois features ajoutées à GearShare (avis, liste, mes réservations). Les prompts sont
dans [traces-prompts.md](traces-prompts.md), le détail de chaque revue dans
`docs/features/<nom>/review.md`.

## 1. Ce que j'ai délégué

Je travaille seul sur un projet prévu pour deux. J'ai beaucoup délégué, souvent trop :

- la séance 6 (avis) tient en un seul prompt, « fait la séance 6 » ;
- pour Mes réservations, j'ai répondu aux questions de cadrage du skill (le choix de la
  feature, le périmètre, la fuite à corriger), mais les décisions de la section 7 de la fiche
  ont été prises par l'agent (« prends les meilleures décisions ») ;
- je n'ai relu aucun plan avant le code. Les fiches et plans d'avis et de Mes réservations
  sont marqués « validés », mais la validation, c'est l'agent qui enchaîne.

Le flow de la séance 6 suppose que l'humain valide la fiche et le plan. C'est l'étape que j'ai
sautée, et la plupart des erreurs ci-dessous ont été trouvées plus tard qu'elles auraient pu
l'être.

## 2. Où l'agent s'est trompé

| Feature | Erreur | Comment je l'ai vue | Correction |
|---|---|---|---|
| Liste V1 | Code poussé directement sur `main`, sans fiche, plan ni PR. Il a suivi ma consigne « pas de branche » sans me rappeler que l'évaluation demande le flow. | En relisant `PRESENTATION.md` le 2026-12-11. | Fiche et plan écrits après coup, V2 repassée par le flow complet (PR #3). |
| Liste V1 | Aucun test automatique ; `%` et `_` non échappés (« _ » renvoyait tous les objets) ; `/items?page=abc` affichait du JSON brut. | En écrivant la fiche après coup. | V2 : 30 tests (10 backend, 20 frontend), échappement, lecture tolérante de la page. |
| Liste V2 | `/items?page=99999999999999999999999` donnait une erreur 500 (`bigint out of range`). Le défaut existait dans l'API depuis la séance 4 ; le plan V2 ne l'avait pas prévu. | Recette avec curl, en essayant des adresses absurdes. | `skip` borné dans l'API, `page` borné dans le frontend, deux tests. |
| Avis | Revue faite par l'agent dans la conversation où il avait écrit le code, alors que le TP demande une session neuve. Elle n'a trouvé que des défauts de forme. | Il l'a signalé lui-même à la fin de la séance. | Relecture à contexte vierge faite le 2026-12-18 (voir `features/avis/review.md`). |
| Avis | La réputation publique donnait `reservation_id` et le nom de l'auteur : on savait qui avait emprunté quoi. | Par hasard, en écrivant le plan de Mes réservations, trois semaines après la fusion. | Schéma public sans `reservation_id` (PR #2). |
| Avis | Une note « ² » dans le formulaire donnait une erreur 500 (`"²".isdigit()` est vrai, `int("²")` échoue). Même erreur refaite plus tard dans la liste V2 (`--3`), vue cette fois avant le commit. | Relecture à contexte vierge. | `try/except`, test rouge sans le correctif (PR #4). |
| Avis | L'API acceptait un commentaire fait d'espaces ; seul le frontend le nettoyait. | Relecture à contexte vierge. | Normalisé dans le schéma (PR #4). |
| Mes réservations | `avis_laisse`, champ ajouté par l'agent, restait visible des tiers. Avec les avis signés publics, on pouvait deviner qui avait emprunté quel créneau. L'agent cherchait justement ce type de fuite et ne l'a pas vue dans son propre ajout. | Revue par un agent à contexte vierge. | Masqué pour les tiers, test ajouté (rouge si on retire le masquage). |
| Mes réservations | Test fragile : il comparait l'id de Bob aux entiers de la réponse, alors que deux séquences différentes peuvent donner le même id. | En relisant le test pendant l'étape 1. | Égalité sur la réponse complète. |
| Mes réservations | `?statut=conflit` dans l'adresse après un refus, alors que `statut` est le nom du filtre de la nouvelle page : l'API aurait répondu 422. | À l'étape 4, en branchant la page. | Renommé `erreur=conflit`. |
| Mes réservations | Plan pas à jour (fichiers touchés non prévus, méthode renommée). | Revue. | Plan corrigé. |

À part : une fuite plus ancienne, que personne n'avait vue. Depuis la séance 5, n'importe quel
utilisateur connecté pouvait lister toutes les réservations et ouvrir le détail de n'importe
laquelle. Les tests d'autorisation de la séance 5 vérifiaient les écritures (annuler, créer),
pas les lectures. L'agent l'a trouvée en lisant le code pour la fiche de Mes réservations ;
elle est corrigée dans la PR #2 (US-05).

## 3. Fausses alertes

- Un « è » mal stocké pendant la recette d'avis : c'était curl sous Windows qui envoyait le
  texte dans le mauvais encodage, pas l'application.
- Sous Git Bash, curl réécrit `retour=/mes-reservations` en chemin Windows : le frontend
  refusait la redirection (comportement correct). Recette rejouée avec `MSYS_NO_PATHCONV=1`.

Dans les deux cas l'agent a d'abord cru à un bug de l'appli. Il a fallu rejouer la requête
autrement pour trancher.

## 4. Ce qui a marché

- **La revue à contexte vierge.** C'est elle qui a trouvé le seul vrai défaut de sécurité de
  Mes réservations, et l'erreur 500 d'avis que la première revue (faite par l'agent auteur)
  avait laissée passer. Un relecteur qui n'a pas écrit le code ne partage pas ses angles morts.
- **« Casser la règle ».** Retirer volontairement un contrôle et vérifier qu'un test passe au
  rouge. Ça a montré qu'un test d'AC-02.4 (Mes réservations) restait vert quoi qu'on fasse, et
  que sans la contrainte `UNIQUE` des avis, un seul test le voit (le doublon simultané).
- **Un test par critère** (`test_ac_<story>_<critère>`) : un grep suffit pour vérifier qu'aucun
  critère n'est oublié.
- **Le skill de fiche** pose des questions avant d'écrire : c'est pendant ces questions que la
  fuite des réservations est apparue, avant toute ligne de code.
- **La recette avec des entrées absurdes** (page énorme, `<script>`, recherche « _ ») trouve
  ce que les tests écrits à partir des critères ne cherchent pas.

## 5. Ce que je ferais autrement

- Relire et corriger le plan avant de dire « vas-y ». C'est court, et c'est là que les erreurs
  coûtent le moins.
- Ne pas donner de consigne de méthode (« pas de branche ») sans vérifier qu'elle est
  compatible avec ce qui est évalué. L'agent ne m'a pas contredit.
- Faire la revue à contexte vierge dès la première feature.
- Tester les lectures autant que les écritures dans la matrice d'autorisation.
