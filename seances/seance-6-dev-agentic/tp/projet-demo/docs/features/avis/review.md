# Revue — Avis sur les prêts terminés

**Branche** : `feature/avis`, fusionnée par la PR #1 le 2026-11-27
**Revues** : 2026-11-27 (première revue), 2026-12-18 (relecture à contexte vierge)

## 1. Comment la revue a été faite

- **2026-11-27** : revue faite par l'agent qui avait écrit le code, dans la même conversation,
  avec la checklist de `.claude/agents/relecteur.md`. Le TP demande une session neuve : cette
  revue ne compte donc qu'à moitié, l'agent relisait ses propres choix.
- **2026-12-18** : relecture a posteriori par un agent à contexte vierge, mêmes consignes, sur
  le diff de la PR #1 (`3263fde^1..3263fde^2`) comparé au projet de la séance 5. Pour chaque
  défaut, il a vérifié s'il était encore présent sur `main` (la feature Mes réservations a
  touché aux avis depuis).
- Relecture humaine : je suis seul dans le groupe, la relecture par un autre membre n'a donc
  pas été possible. J'ai relu moi-même le diff et le rapport du relecteur dans la PR.

## 2. Première revue (2026-11-27)

| # | Défaut | Suite |
|---|---|---|
| 1 | Aiguillage implicite des statuts dans `changer_statut` : tout statut autre que « terminee » partait vers l'annulation. Un statut ajouté plus tard au schéma aurait annulé la réservation. | Corrigé : un cas par statut, `ValueError` sinon (`5f30a13`). |
| 2 | Ligne d'import trop longue dans `models/avis.py`. | Corrigé (`5f30a13`). |
| 3 | Le repository des avis lève une erreur métier (`ConflitMetier`) quand le `UNIQUE` saute, alors que `AGENTS.md` réserve les repositories à l'accès base. | Écarté : c'est le seul endroit où l'on voit l'`IntegrityError` du SAVEPOINT. |
| 4 | Pas de pagination des avis dans la réputation. | Écarté : volume du projet. |

« Casser la règle » sur 4 contrôles : rouge à chaque fois. Sans la contrainte `UNIQUE`, seul le
test du doublon simultané passe au rouge (noté en commentaire dans le test).

## 3. Relecture à contexte vierge (2026-12-18)

Résultat : 3 défauts réels, dont 2 déjà corrigés par la suite sans que la première revue les ait
vus.

| # | Gravité | Défaut | Encore sur `main` ? | Suite |
|---|---|---|---|---|
| 1 | à corriger | La réputation publique donnait `reservation_id` et le nom de l'auteur de chaque avis : un visiteur savait qui avait emprunté sur quelle réservation. | Non | Corrigé dans la PR #2 (`AvisPublicRead`), trouvé à l'époque en écrivant le plan de Mes réservations. |
| 2 | à corriger | La page de l'annonce ne demande que 20 réservations, triées de la plus ancienne à la plus récente : au-delà, le prêteur ne voyait plus le bouton « Clôturer » ni l'emprunteur le formulaire d'avis. | En partie | Depuis la PR #2, les actives passent en premier et la page Mes réservations donne un autre accès. La page annonce reste limitée à 20 lignes : noté comme limite. |
| 3 | à corriger | Note « ² » envoyée dans le formulaire : `"²".isdigit()` est vrai mais `int("²")` échoue, erreur 500 au lieu du 422. | Oui | Corrigé : `try/except` (`ef68a65`), test frontend rouge sans le correctif. |
| 4 | mineur | L'API acceptait un commentaire vide ou fait d'espaces et le stockait (le frontend le nettoyait, pas l'API). | Oui | Corrigé : ramené à `None` dans le schéma (`8d488d2`), test ajouté. |
| 5 | mineur | Le repository lève une erreur métier. | Oui | Déjà écarté en première revue, même raison. |
| 6 | mineur | Clôture possible avant même le début du prêt : l'emprunteur peut alors noter un prêt qui n'a pas eu lieu. Conforme au plan, mais la fiche justifiait la clôture anticipée par un retour anticipé, ce qui suppose un prêt commencé. | Oui | Gardé, ajouté aux questions ouvertes ci-dessous. |
| 7 | mineur | Annulation et clôture simultanées : pas de verrou de ligne, la dernière écriture gagne. | Oui | Gardé : théorique, même schéma que l'annulation depuis la séance 4. |
| 8 | mineur | `nombre_avis` et la liste viennent de deux requêtes : ils peuvent différer si un avis arrive entre les deux. | Oui | Gardé, sans effet visible au volume du projet. |
| 9 | mineur | Moyenne affichée avec une décimale alors que l'API en donne deux. | Oui | Gardé (choix d'affichage). |
| 10 | mineur | Clé étrangère `avis.reservation_id` non nommée dans la migration (nom choisi par PostgreSQL). | Oui | Gardé : il faudrait une migration pour la renommer. |

Vérifié sans défaut : validation dans les schémas, codes 404/403/409/422 conformes au plan, un
`test_ac_...` par critère (18), contraintes nommées et testées en base, migration réversible,
identité tirée du jeton, commentaire échappé par Jinja2.

## 4. Questions ouvertes ajoutées

- Faut-il interdire la clôture d'un prêt qui n'a pas commencé (`date_debut` dans le futur) ?
  Aujourd'hui le prêteur peut « terminer » au lieu d'annuler.
- Faut-il paginer les réservations de la page annonce ?

## 5. Ce que je retiens

- La première revue, faite par l'agent qui avait écrit le code, n'a trouvé que des défauts de
  forme. La relecture à contexte vierge a trouvé une fuite de données et une erreur 500.
- Le défaut 1 a été vu par hasard trois semaines plus tard, en travaillant sur une autre
  feature. Une relecture neuve dès la PR #1 l'aurait trouvé avant la fusion.
