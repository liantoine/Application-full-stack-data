# Revue — Liste V2 (recherche et adresses robustes)

**Branche** : `feature/liste-v2` (base `main`)
**Date** : 2026-12-18

## 1. Comment la revue a été faite

- Relecteur : un agent à contexte vierge, avec les consignes de `.claude/agents/relecteur.md`
  (fiche, plan, `AGENTS.md`, `git diff main...HEAD`, tests, checklist). Il ne modifie rien.
- Ajouts au prompt : vérifier l'échappement de `%`, `_` et `\`, la lecture tolérante de `page`
  et `disponible`, la gestion du 422, les bornes `SKIP_MAX` / `PAGE_MAX`, et raisonner sur
  « casser la règle » pour chaque test.
- Tests au moment de la revue : 151 backend, 35 frontend, tous verts.
- Relecture humaine : je suis seul dans le groupe, la relecture par un autre membre n'a donc
  pas été possible. J'ai relu moi-même le diff et le rapport du relecteur dans la PR.

## 2. Défauts relevés et suite donnée

Aucun défaut bloquant.

| # | Gravité | Défaut | Suite |
|---|---|---|---|
| 1 | à corriger | Tout 422 de l'API sur la liste était affiché comme « recherche trop longue ». Juste aujourd'hui (seul `q` peut être refusé), faux dès qu'une borne change. | Corrigé : le message n'est donné que si l'erreur vise `q`, sinon page d'erreur générale. Test ajouté. |
| 2 | mineur | Fiche : renvoi vers la mauvaise section pour US-04. | Corrigé. |
| 3 | mineur | Fiche, sections 6.2 et 6.3 : décrivent la V1 sans dire ce que la V2 a corrigé. | « Corrigé en V2 » ajouté sur chaque risque concerné. |
| 4 | mineur | Plan, section 4 : dit encore « aucun test automatisé ». | Renvoi vers la section 7.3. |
| 5 | mineur | La limite de 100 écrite à trois endroits. | Constante `RECHERCHE_MAX` dans le router frontend, reprise par le template et le message. Elle reste écrite une fois de plus dans l'API (deux services séparés). |
| 6 | mineur | `int()` accepte aussi `"1_0"`, `"+3"` ou des chiffres non latins. | Écarté : toujours une page valide, sans conséquence. |
| 7 | mineur | À la page `PAGE_MAX`, « Suivant » ramène sur la même page. | Corrigé, test ajouté. Théorique (plus de 100 000 objets). |
| 8 | remarque | L'étape 5 a été ajoutée au plan dans le même commit que son code. | Assumé : elle vient de la recette, c'est écrit dans le plan. |

## 3. Erreurs de l'agent pendant l'implémentation

- **Erreur 500 non prévue** : le plan V2 rendait `page` tolérant sans borner le nombre. La
  recette avec `page=99999999999999999999999` a donné une erreur 500 (`bigint out of range`
  dans PostgreSQL). Le défaut existait déjà dans l'API (`skip` sans borne haute depuis la
  séance 4). Ajouté comme étape 5.
- **Première version de la lecture de `page`** : `page.lstrip("-").isdigit()` puis `int()`
  plantait sur `--3`. Vu en relisant le diff avant le commit, remplacé par un `try/except`.
- **Recette** : la première version du script curl écrivait dans `/tmp`, que curl (programme
  Windows) ne trouvait pas. Rien à voir avec l'appli.

## 4. Ce que je retiens

- Les tests écrits à partir des critères ne cherchent pas les entrées absurdes ; la recette
  si. L'erreur 500 n'était couverte par aucun critère.
- Rendre un paramètre tolérant (accepter n'importe quel texte) déplace le problème : il faut
  ensuite borner ce qu'on en fait.
