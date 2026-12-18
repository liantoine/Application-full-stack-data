-- Exécuté par l'image postgres au premier démarrage seulement (volume vide).
-- Base des tests pytest, pour que docker compose run --rm backend pytest marche après un clone.
CREATE DATABASE gearshare_test;
