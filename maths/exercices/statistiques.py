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


# ------------------------------------------------------------------ loterie (combinatoire, loi hypergéométrique)

LOTTERY_GAMES = {
    "Lotto (6 sur 45)": [(45, 6)],
    "EuroMillions (5 sur 50 + 2 étoiles sur 12)": [(50, 5), (12, 2)],
    "Personnalisé": None,
}
DRAWS_PER_WEEK = 2          # Lotto : mercredi et samedi ; EuroMillions : mardi et vendredi
LIFETIME_YEARS = 60


def parse_count(text):
    try:
        value = int(text.strip())
    except ValueError:
        raise ValueError("Nombre entier attendu") from None
    if value < 1:
        raise ValueError("Nombre entier strictement positif attendu")
    return value


def big(n):
    """8145060 -> '8 145 060'"""
    return f"{n:,}".replace(",", "\u202f")


def pct(p):
    """Pourcentage lisible même pour de très petites probabilités."""
    x = 100 * p
    if x >= 1 or x == 0:
        return f"{x:.3g} %"
    decimals = -math.floor(math.log10(x)) + 2      # 3 chiffres significatifs : 0.0000123 %
    return f"{x:.{decimals}f} %"


def solve_lottery(v):
    pools = LOTTERY_GAMES[v["game"]]
    if pools is None:
        if not v["n"] or not v["k"]:
            raise ValueError("Jeu personnalisé : indique le nombre de numéros et le nombre de numéros à cocher.")
        if v["k"] >= v["n"] or v["n"] > 1000:
            raise ValueError("Il faut moins de numéros à cocher que de numéros (et au plus 1000 numéros).")
        pools = [(v["n"], v["k"])]
    grids = v["grids"] or 1

    sizes = [math.comb(n, k) for n, k in pools]
    total = math.prod(sizes)
    grids = min(grids, total)
    p = grids / total

    formula = " × ".join(f"C({n} ; {k})" for n, k in pools)
    detail = " × ".join(big(c) for c in sizes)
    messages = [
        f"Nombre de grilles différentes : {formula} = {detail + ' = ' if len(pools) > 1 else ''}{big(total)}",
        f"où C(n ; k) = n! / (k! · (n − k)!) compte les façons de choisir k numéros parmi n, sans tenir compte de l'ordre.",
        f"Probabilité de gagner le jackpot avec {grids} grille{'s' if grids > 1 else ''} : "
        f"1 chance sur {big(round(total / grids))}, soit {pct(p)}",
    ]

    heads = math.log2(1 / p)
    messages.append(f"C'est à peu près aussi probable que d'obtenir {round(heads)} fois « pile » d'affilée "
                    f"en lançant une pièce (1 chance sur 2^{round(heads)} = {big(2 ** round(heads))}).")

    draws_per_year = 52 * DRAWS_PER_WEEK
    years = 1 / p / draws_per_year
    lifetime_draws = LIFETIME_YEARS * draws_per_year
    lifetime = 1 - (1 - p) ** lifetime_draws
    messages += [
        f"En jouant à chaque tirage ({DRAWS_PER_WEEK} par semaine), il faudrait attendre en moyenne "
        + (f"{big(round(years))} ans" if years >= 2 else f"{fmt(1 / p, 1)} tirages (≈ {fmt(1 / p / DRAWS_PER_WEEK, 1)} semaines)")
        + " pour gagner une fois le jackpot"
        + (f" (≈ {fmt(years / 300_000, 1)} fois l'âge d'Homo sapiens)." if years > 300_000 else "."),
        f"Probabilité de le gagner au moins une fois en {LIFETIME_YEARS} ans de jeu ({big(lifetime_draws)} tirages) : "
        f"1 − (1 − p)^{lifetime_draws} = {pct(lifetime)}",
    ]

    # loi hypergéométrique sur la première urne : P(j bons numéros) = C(k ; j) · C(n − k ; k − j) / C(n ; k)
    n, k = pools[0]
    probs = [math.comb(k, j) * math.comb(n - k, k - j) / math.comb(n, k) for j in range(k + 1)]
    rows = [["Bons numéros"], ["Probabilité"], ["1 chance sur"]]
    for j, q in enumerate(probs):
        rows[0].append(str(j))
        rows[1].append(pct(q))
        rows[2].append(big(round(1 / q)) if 1 / q >= 100 else fmt(1 / q, 2))
    title = ("Nombre de bons numéros" + (" (hors étoiles)" if len(pools) > 1 else "")
             + " pour UNE grille (ne dépend pas du nombre de grilles jouées) :")
    messages += [title, Table(rows),
                 f"Formule (loi hypergéométrique) : P(j bons) = C({k} ; j) · C({n - k} ; {k} − j) / C({n} ; {k})"]

    axes = plt.gca()
    bars = axes.bar(range(k + 1), probs, color=['#4c8dff'] * k + ['#e5322d'])
    axes.set_yscale('log')
    axes.set_xticks(range(k + 1))
    axes.set_xlabel("Nombre de bons numéros" + (" (hors étoiles)" if len(pools) > 1 else ""))
    axes.set_ylabel("Probabilité (échelle logarithmique)")
    plural = 's' if grids > 1 else ''
    axes.set_title(f"{v['game']}\nJackpot avec {grids} grille{plural} par tirage : 1 chance sur {big(round(total / grids))}"
                   f"\nRépartition des bons numéros pour UNE grille", fontsize=10)
    for bar, q in zip(bars, probs):
        axes.annotate(pct(q), (bar.get_x() + bar.get_width() / 2, q), ha='center', va='bottom', fontsize=8)
    axes.grid(True, axis='y', alpha=.4)
    return messages


EXERCISES = [
    Exercise("statistique-1-variable", "Série statistique à une variable", "3e", [
        Field("data", "Données", parse_list, "12 ; 15 ; 9 ; 12 ; 18 ; 14 ; 12 ; 10"),
    ], solve_one_variable,
        "Moyenne, médiane, mode, quartiles, écart-type, tableau des effectifs et boîte à moustaches."),
    Exercise("chances-loterie", "Chances de gagner à la loterie", "5e", [
        Field("game", "Jeu", options=list(LOTTERY_GAMES)),
        Field("n", "Nombre de numéros (jeu personnalisé)", parse_count, "", required=False),
        Field("k", "Numéros à cocher (jeu personnalisé)", parse_count, "", required=False),
        Field("grids", "Grilles jouées par tirage", parse_count, "1", required=False),
    ], solve_lottery,
        "Combinaisons, probabilité du jackpot, loi hypergéométrique… et pourquoi il vaut mieux garder son argent."),
]
