# GearShare

Prêt de matériel entre étudiants. C'est le projet évalué du module : le socle construit
pendant les séances 1 à 6, plus les features ajoutées avec le flow de la séance 6 (fiche, plan,
branche, PR, revue, merge).

## Démarrer

```bash
cp .env.example .env
docker compose up --build
```

- Site : http://localhost:8080 (créer un compte avec « S'inscrire »)
- API : http://localhost:8000/docs

Les mêmes commandes marchent depuis la racine du dépôt (son `docker-compose.yml` inclut celui
de ce dossier). Le service `migrate` applique les migrations Alembic avant le démarrage du backend. Sur une base
neuve, la base de test `gearshare_test` est créée en même temps (`db/init/`).

Tests (depuis la racine ou depuis ce dossier) :

```bash
docker compose run --rm backend pytest
docker compose run --rm --no-deps frontend pytest
```

Depuis ce dossier, le projet Compose s'appelle `projet-demo`, comme celui de la séance 5 : ils
partagent le même volume. Depuis la racine il s'appelle `gearshare`, avec sa propre base.

## Features ajoutées

| Feature | Fiche | Plan | Revue | PR |
|---|---|---|---|---|
| Avis sur les prêts terminés (clôture, avis, réputation) | [fiche](docs/features/avis/fiche.md) | [plan](docs/features/avis/plan.md) | [revue](docs/features/avis/review.md) | #1, correctifs #4 |
| Recherche, filtre et pagination de la liste | [fiche](docs/features/liste/fiche.md) | [plan](docs/features/liste/plan.md) | [revue](docs/features/liste/review.md) | #3 (V2) |
| Mes réservations (et fermeture d'une fuite de données) | [fiche](docs/features/mes-reservations/fiche.md) | [plan](docs/features/mes-reservations/plan.md) | [revue](docs/features/mes-reservations/review.md) | #2 |
| Modifier et supprimer son annonce | [fiche](docs/features/gerer-annonce/fiche.md) | [plan](docs/features/gerer-annonce/plan.md) | [revue](docs/features/gerer-annonce/review.md) | #8 |

La V1 de la liste a été codée directement sur `main`, sans fiche ni plan ; ils ont été écrits
après coup et la V2 est repassée par le flow complet (voir la fiche).

## Démarche

- Revues : seul dans le groupe, chaque PR a été relue par l'agent `relecteur` dans une
  session neuve (contexte vierge), puis par moi. Détail dans chaque `review.md`.
- [AGENTS.md](AGENTS.md) : instructions du projet pour l'agent (stack, commandes, conventions,
  interdits).
- `.claude/skills/fiche-feature/` : skill de rédaction des fiches ; `.claude/agents/` : agents
  `planificateur` et `relecteur`.
- [docs/traces-prompts.md](docs/traces-prompts.md) : les prompts utilisés pour chaque feature,
  avec les itérations.
- [docs/retour-experience.md](docs/retour-experience.md) : où l'agent s'est trompé, comment je
  l'ai vu, ce qui a été corrigé.
- Choix techniques des séances précédentes : `docs/choix-migrations.md`,
  `docs/review-couches.md`, `docs/review-migrations.md`, `docs/cas-tests-chevauchement.md`.
