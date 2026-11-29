"""Statistiques : série statistique à une variable."""
import math
from collections import Counter

import matplotlib.pyplot as plt

from .commun import Exercise, Field, Table, fmt, parse_list


def solve_one_variable(v):
    data = sorted(v["data"])
    n = len(data)
    mean = sum(data) / n
    if n % 2:
        median = data[n // 2]
    else:
        median = (data[n // 2 - 1] + data[n // 2]) / 2
    # quartiles : plus petite valeur telle qu'au moins 25 % (75 %) des données lui sont inférieures ou égales
    q1 = data[math.ceil(n / 4) - 1]
    q3 = data[math.ceil(3 * n / 4) - 1]
    variance = sum((x - mean) ** 2 for x in data) / n
    counts = Counter(data)
    top = max(counts.values())
    modes = [x for x, k in sorted(counts.items()) if k == top]

    messages = [
        f"Effectif total : n = {n}",
        f"Série ordonnée : {' ; '.join(fmt(x) for x in data)}" if n <= 40 else f"Minimum : {fmt(data[0])}",
        f"Minimum = {fmt(data[0])} ; maximum = {fmt(data[-1])} ; étendue = {fmt(data[-1] - data[0])}",
        f"Moyenne x̄ = {fmt(mean)}",
        f"Médiane = {fmt(median)}",
        ("Mode : " + " ; ".join(fmt(x) for x in modes) + f" (effectif {top})") if top > 1
        else "Pas de mode : chaque valeur n'apparaît qu'une fois.",
        f"Quartiles : Q1 = {fmt(q1)} ; Q3 = {fmt(q3)} ; écart interquartile Q3 - Q1 = {fmt(q3 - q1)}",
        f"Variance σ² = {fmt(variance)} ; écart-type σ = {fmt(math.sqrt(variance))}",
    ]

    values = sorted(counts)
    if len(values) <= 15:
        cumulated, rows = 0, [["Valeur"], ["Effectif"], ["Fréquence (%)"], ["Effectif cumulé"]]
        for x in values:
            cumulated += counts[x]
            rows[0].append(fmt(x))
            rows[1].append(str(counts[x]))
            rows[2].append(fmt(100 * counts[x] / n, 1))
            rows[3].append(str(cumulated))
        messages += ["Tableau des effectifs :", Table(rows)]

    # graphes : diagramme en bâtons (ou histogramme) + boîte à moustaches
    top_axes = plt.subplot(2, 1, 1)
    if len(values) <= 25:
        width = (max(values) - min(values)) / 40 or 0.5
        top_axes.bar(values, [counts[x] for x in values], width=width, color='#4c8dff')
        top_axes.set_title("Diagramme en bâtons")
    else:
        top_axes.hist(data, bins='auto', color='#4c8dff', edgecolor='white')
        top_axes.set_title("Histogramme")
    top_axes.axvline(mean, color='red', linestyle='--', label=f"Moyenne {fmt(mean, 2)}")
    top_axes.legend()
    top_axes.grid(True, alpha=.4)

    box_axes = plt.subplot(2, 1, 2)
    box_stats = [{"whislo": data[0], "q1": q1, "med": median, "q3": q3, "whishi": data[-1], "fliers": []}]
    try:        # matplotlib ≥ 3.10
        box_axes.bxp(box_stats, orientation='horizontal', showfliers=False, widths=0.5)
    except TypeError:   # versions plus anciennes (dont celle de Pyodide, dans le navigateur)
        box_axes.bxp(box_stats, vert=False, showfliers=False, widths=0.5)
    box_axes.set_title("Boîte à moustaches (min, Q1, médiane, Q3, max)")
    box_axes.set_yticks([])
    box_axes.grid(True, alpha=.4)
    plt.tight_layout()
    return messages


EXERCISES = [
    Exercise("statistique-1-variable", "Série statistique à une variable", "3e", [
        Field("data", "Données", parse_list, "12 ; 15 ; 9 ; 12 ; 18 ; 14 ; 12 ; 10"),
    ], solve_one_variable,
        "Moyenne, médiane, mode, quartiles, écart-type, tableau des effectifs et boîte à moustaches."),
]
