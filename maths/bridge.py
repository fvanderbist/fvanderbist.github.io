"""Pont entre la page web statique (JavaScript) et les exercices Python.
Exécuté dans le navigateur par Pyodide : aucun serveur n'est nécessaire.
Testable aussi en Python « normal » (python -c "import bridge; print(bridge.catalogue())")."""
import base64
import io
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from exercices import DOMAINS, EXERCISES, has_graph


def catalogue():
    """Liste des domaines et exercices (avec leurs champs) au format JSON, pour construire la page."""
    return json.dumps([
        {"domain": domain, "exercises": [
            {"key": e.key, "title": e.title, "level": e.level, "help": e.help, "packages": list(e.packages),
             "fields": [{"name": f.name, "label": f.label, "placeholder": f.placeholder,
                         "required": f.required, "options": f.options} for f in e.fields]}
            for e in exercises]}
        for domain, exercises in DOMAINS.items()
    ])


def run(key, raw_json):
    """Résout un exercice à partir des saisies brutes (JSON nom -> texte).
    Renvoie du JSON : {"field_errors": {...}} | {"error": "..."} | {"results": [...], "image": base64|null}"""
    exercise = EXERCISES[key]
    raw = json.loads(raw_json)

    values, field_errors = {}, {}
    for field in exercise.fields:
        try:
            values[field.name] = field.parse(raw.get(field.name, ""))
        except ValueError as e:
            field_errors[field.name] = str(e)
    if field_errors:
        return json.dumps({"field_errors": field_errors})

    plt.figure(figsize=(7, 6))
    try:
        try:
            messages = exercise.solve(values)
        except ValueError as e:         # cas impossible (points alignés, droites parallèles...)
            return json.dumps({"error": str(e)})
        image = None
        if has_graph():
            buf = io.BytesIO()
            plt.savefig(buf, format="png", bbox_inches="tight", dpi=100)
            image = base64.b64encode(buf.getvalue()).decode("ascii")
    finally:
        plt.close("all")

    results = [{"table": m.rows} if hasattr(m, "rows") else {"text": str(m)} for m in messages]
    return json.dumps({"results": results, "image": image})
