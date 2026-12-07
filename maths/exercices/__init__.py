"""Catalogue des exercices, regroupés par domaine (programme de 3e à 5e secondaire, FWB).

Pour ajouter un exercice : écrire sa fonction `solve` et l'ajouter à la liste EXERCISES du module
de son domaine. Il apparaît alors automatiquement dans la console (calculs.py) et sur le web (calculs_forweb.py)."""
from . import algebre, fonctions, geometrie, statistiques, suites, trigonometrie
from .commun import Exercise, Field, Table, has_graph

# ordre d'affichage des domaines
DOMAINS = {
    "Algèbre": algebre.EXERCISES,
    "Fonctions": fonctions.EXERCISES,
    "Géométrie analytique": geometrie.EXERCISES,
    "Trigonométrie": trigonometrie.EXERCISES,
    "Suites": suites.EXERCISES,
    "Statistiques": statistiques.EXERCISES,
}

EXERCISES = {exercise.key: exercise for exercises in DOMAINS.values() for exercise in exercises}
DOMAIN_OF = {exercise.key: domain for domain, exercises in DOMAINS.items() for exercise in exercises}
