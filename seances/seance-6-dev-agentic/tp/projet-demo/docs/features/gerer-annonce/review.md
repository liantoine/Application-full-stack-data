# Revue — Modifier et supprimer son annonce

**Branche** : `feature/gerer-annonce` (base `main`)
**Date** : 2026-12-18

## 1. Comment la revue a été faite

- Relecteur : un agent à contexte vierge, avec les consignes de `.claude/agents/relecteur.md`
  (fiche, plan, `AGENTS.md`, `git diff main...HEAD`, tests, checklist). Il ne modifie rien.
- Ajouts au prompt : ordre des contrôles dans la suppression (un tiers ne doit rien apprendre
  des réservations), pas de suppression par un GET, case « Disponible » décochée, réutilisation
  du formulaire de création, cas 401/403/404 des quatre nouvelles routes, tout chemin pour
  toucher l'annonce d'un autre, cohérence du faux `api_client` avec la vraie API.
- Tests au moment de la revue : 159 backend, 52 frontend, tous verts.
- Relecture humaine : je suis seul dans le groupe, la relecture par un autre membre n'a donc
  pas été possible. J'ai relu moi-même le diff et le rapport du relecteur dans la PR.

## 2. Défauts relevés et suite donnée

| # | Gravité | Défaut | Suite |
|---|---|---|---|
| 1 | à corriger | Une saisie invalide envoyée par un tiers, ou sur une annonce inexistante, réaffichait le formulaire de modification (422) au lieu de « pas le droit » ou « page inexistante ». L'API valide le corps avant que le service ne vérifie l'annonce. Pas de fuite ni de modification, mais AC-01.6 et AC-01.8 n'étaient pas respectés. | Corrigé : le frontend revérifie l'annonce avant de réafficher. Deux tests, rouges sans le correctif. Vérifié sur la vraie stack (403, 404, 422 pour le propriétaire). |
| 2 | à corriger | Le faux `update_item` des tests vérifiait la propriété avant la saisie, l'inverse de la vraie API : c'est pour ça que le défaut 1 passait. | Ordre aligné sur l'API, commentaire corrigé. |
| 3 | mineur | Aucun test ne protégeait l'affichage du formulaire de création, désormais partagé. | `test_formulaire_de_creation_inchange` ajouté. |
| 4 | mineur | `delete_item` est arrivé avec l'étape 2, pas la 3. | Noté dans le plan. |
| 5 | mineur | La création ne nettoie pas les espaces de la description, la modification si. | Écarté de cette PR : écart antérieur à la feature, noté ici. |

Vérifié sans défaut : un tiers reçoit 403 même si l'objet a une réservation active (il
n'apprend rien), aucune suppression par GET, case décochée bien envoyée à `false`, page de
confirmation correcte après un refus, aucun chemin pour modifier ou supprimer l'annonce d'un
autre, un `test_ac_...` par critère.

## 3. Erreurs de l'agent pendant l'implémentation

- **Ordre des refus de l'API mal supposé** : le plan disait que les pages vérifient la
  propriété « et le backend revérifie à l'envoi », sans voir que le backend répond 422 avant
  403. Le faux client des tests reproduisait la même hypothèse : test et code avaient la même
  erreur, c'est la revue qui l'a vue en essayant avec curl.
- **Apostrophe échappée** : un test cherchait « n'existe pas » dans le HTML, où Jinja écrit
  `n&#39;existe`. Même piège que dans Mes réservations ; corrigé avec `html.unescape`.
- **Matrice d'autorisation** : la suppression par la propriétaire était attendue à 204 sur un
  objet qui a une réservation active. Avec la nouvelle règle elle donne 409 ; ligne changée et
  le 204 couvert par `test_ac_02_4`.

## 4. Ce que je retiens

- Un faux client de test écrit par la même personne (ou le même agent) que le code reproduit
  ses hypothèses. Il faut le comparer à la vraie API, pas au code qu'il sert à tester.
- La recette avec curl et la revue ont encore trouvé ce que les tests ne voyaient pas.
