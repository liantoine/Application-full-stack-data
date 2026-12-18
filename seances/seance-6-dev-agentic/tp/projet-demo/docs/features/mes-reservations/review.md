# Revue — Mes réservations

**Branche** : `feature/mes-reservations` (base `main`)
**Date** : 2026-12-18

## 1. Comment la revue a été faite

- Relecteur : un agent à contexte vierge, avec les consignes de `.claude/agents/relecteur.md`
  (fiche, plan, `AGENTS.md`, `git diff main...HEAD`, tests, checklist). Il ne modifie rien.
- Ajouts au prompt par rapport à la checklist : chercher tout chemin (API ou frontend) par
  lequel un tiers apprendrait qui emprunte quoi, vérifier que la page d'une annonce garde ses
  boutons, ne signaler que des défauts vérifiés dans le code.
- Résultat des tests au moment de la revue : 140 backend, 17 frontend, tous verts.
- Relecture humaine : je suis seul dans le groupe, la relecture par un autre membre n'a donc
  pas été possible. J'ai relu moi-même le diff et le rapport du relecteur dans la PR.

## 2. Défauts relevés et suite donnée

| # | Gravité | Défaut | Suite |
|---|---|---|---|
| 1 | à corriger | `avis_laisse` restait visible pour un tiers. Croisé avec la réputation publique (avis signés), il permet de relier un nom à un créneau : deux prêts terminés, un seul avec avis, un seul avis signé « Bob ». Contraire à AC-05.2. | Corrigé : `avis_laisse` vaut `None` pour un tiers, comme l'emprunteur. Test ajouté (`test_ac_05_2_un_tiers_ne_sait_pas_quel_pret_a_recu_un_avis`), rouge si on retire le masquage. |
| 2 | mineur | Plan pas à jour : `models/reservation.py`, `AGENTS.md`, `frontend/tests/__init__.py` non prévus ; `routers/avis.py` et `test_avis.py` prévus mais pas touchés ; `list` devenu `list_par_item`. | Plan mis à jour. |
| 3 | mineur | `test_ac_02_4_aucun_pret` vrai d'office (aucun objet d'Alice réservé) et sans vérification du code de statut. | Test resserré (code 200, liste exacte). Limite : retirer la clause « propriétaire » de la requête ne le fait pas passer au rouge, ce sont `test_ac_02_1` et `test_ac_05_1` qui protègent cette règle. Le message d'AC-02.4 est testé côté frontend. |
| 4 | mineur | Laisser un avis sur la réservation d'un autre donne 403 si elle existe, 404 sinon : même moyen de tester l'existence que l'annulation, déjà noté. | Ajouté aux questions ouvertes de la fiche, pas de changement dans cette PR. |

Limite qui reste après la correction 1 : un objet qui n'a qu'un prêt terminé et un seul avis
signé laisse deviner l'emprunteur. Elle vient du choix d'avis publics signés (feature avis) ;
notée dans la fiche, section 9.

## 3. Erreurs de l'agent pendant l'implémentation

Relevées en cours de route, avant la revue :

- **Fuite non prévue par la fiche** : la réputation publique donnait le `reservation_id` de
  chaque avis avec le nom de l'auteur. Vue par l'agent en écrivant le plan, corrigée à
  l'étape 1 (`AvisPublicRead`). Il n'a en revanche pas vu le même problème avec
  `avis_laisse`, qu'il a lui-même ajouté : c'est la revue qui l'a trouvé (défaut 1).
- **Test fragile** : la première version de `test_ac_05_2` vérifiait que l'id de Bob
  n'apparaissait pas parmi les valeurs entières de la réponse. Les ids viennent de séquences
  différentes, l'id de la réservation pouvait être égal à celui de Bob : test instable.
  Remplacé par une égalité sur la réponse complète.
- **Collision de paramètre** : après un refus, l'annonce recevait `?statut=conflit` ; sur la
  nouvelle page, `statut` est le filtre, l'API aurait répondu 422. Vu à l'étape 4, renommé
  `erreur=conflit`.
- **Message échappé** : un message d'erreur avec apostrophe passé en variable était échappé
  par Jinja (`&#39;`), le test frontend échouait. Message reformulé.
- **Fausse alerte en recette** : avec curl sous Git Bash, `retour=/mes-reservations` était
  réécrit en chemin Windows, donc refusé par `chemin_local` (comportement correct de l'appli).
  Recette rejouée avec `MSYS_NO_PATHCONV=1`.

## 4. Ce que je retiens

- Les écarts au plan ont été reportés après coup, et la revue en a encore trouvé : mettre le
  plan à jour à chaque étape, pas à la fin, aurait évité le défaut 2.
- Le relecteur à contexte vierge a trouvé la seule fuite qui restait, alors que l'agent qui
  avait écrit le code avait lui-même cherché ce type de fuite. Garder cette étape.
