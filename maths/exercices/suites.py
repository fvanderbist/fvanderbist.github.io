"""Suites : suites arithmétiques et géométriques (définition, raison, terme général, somme, variations, limite)."""
from fractions import Fraction

import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

from .commun import Exercise, Field, Table, fmt, fmt_q, paren, parse_number

MAX_INDEX = 200          # au-delà, q^n devient illisible et le graphe inutile
SUB = str.maketrans("0123456789-", "₀₁₂₃₄₅₆₇₈₉₋")


def u(index):
    """u(3) -> 'u₃' ; u('n') -> 'uₙ'."""
    return "u" + (str(index).translate(SUB) if isinstance(index, int) else {"n": "ₙ", "n+1": "ₙ₊₁"}.get(index, f"_{index}"))


################### lecture des saisies ###################

def parse_terms(text):
    """Termes séparés par ';' (fractions et virgule décimale permises) -> liste de Fraction exactes."""
    parts = [p for p in text.split(";")] if ";" in text else text.replace(",", " ").split()
    values = [parse_number(p) for p in parts if p.strip()]
    if len(values) < 3:
        raise ValueError("Il faut au moins 3 termes consécutifs (ex. 3 ; 7 ; 11 ; 15)")
    return values


def parse_index(text):
    try:
        n = int(text.strip())
    except ValueError:
        raise ValueError("Nombre entier attendu") from None
    if not 0 <= n <= MAX_INDEX:
        raise ValueError(f"Indice entre 0 et {MAX_INDEX}")
    return n


def parse_index_value(text):
    """'2 ; 12' ou '2, 12' -> (2, Fraction(12)) : indice puis valeur du terme."""
    parts = [p for p in text.split(";") if p.strip()] if ";" in text else text.replace(",", " ").split()
    if len(parts) != 2:
        raise ValueError("Format attendu : indice ; valeur (ex. 2 ; 12)")
    index = parse_index(parts[0])
    return index, parse_number(parts[1])


################### résultats communs ###################

def general_term_arithmetic(start, first, r):
    """uₙ = u₀ + n·r écrit sous forme développée a + b·n."""
    constant = first - start * r
    if r == 0:
        return fmt_q(first)
    slope = "n" if r == 1 else "-n" if r == -1 else f"{paren(r) if '/' in fmt_q(r) else fmt_q(r)}n"
    if constant == 0:
        return slope
    return f"{fmt_q(constant)} {'+' if r > 0 else '-'} {slope.lstrip('-')}"


def arithmetic_results(start, first, r, target):
    """Tout ce qu'on déduit d'une suite arithmétique de premier terme u_start = first et de raison r."""
    value = first + (target - start) * r
    count = target - start + 1
    total = count * (first + value) / 2
    messages = [
        f"Définition : chaque terme s'obtient en AJOUTANT la même raison r au précédent : {u('n+1')} = {u('n')} + r.",
        f"Raison : r = {fmt_q(r)}",
        f"Terme général : {u('n')} = {u(start)} + {f'(n - {start})' if start else 'n'}·r = {general_term_arithmetic(start, first, r)}",
        f"Terme d'indice {target} : {u(target)} = {fmt_q(first)} + {target - start}·{paren(r)} = {fmt_q(value)}",
        f"Somme des {count} termes de {u(start)} à {u(target)} : S = (nombre de termes)·(premier + dernier)/2 "
        f"= {count}·({fmt_q(first)} + {fmt_q(value)})/2 = {fmt_q(total)}",
    ]
    if r > 0:
        messages += ["Sens de variation : r > 0, la suite est strictement croissante.",
                     "Limite : la suite tend vers +∞ (elle diverge)."]
    elif r < 0:
        messages += ["Sens de variation : r < 0, la suite est strictement décroissante.",
                     "Limite : la suite tend vers -∞ (elle diverge)."]
    else:
        messages += ["Sens de variation : r = 0, la suite est constante.", f"Limite : {fmt_q(first)}."]
    messages.append("Graphiquement, les points (n ; uₙ) sont alignés : une suite arithmétique est une fonction affine de n.")
    return messages


def geometric_results(start, first, q, target):
    """Tout ce qu'on déduit d'une suite géométrique de premier terme u_start = first (≠ 0) et de raison q (≠ 0)."""
    exponent = target - start
    value = first * q ** exponent
    count = exponent + 1
    exp_label = f"(n - {start})" if start else "n"
    messages = [
        f"Définition : chaque terme s'obtient en MULTIPLIANT le précédent par la même raison q : {u('n+1')} = q·{u('n')}.",
        f"Raison : q = {fmt_q(q)}",
        f"Terme général : {u('n')} = {u(start)}·q^{exp_label} = {paren(first)}·{paren(q)}^{exp_label}",
        f"Terme d'indice {target} : {u(target)} = {paren(first)}·{paren(q)}^{exponent} = {fmt_q(value)}"
        + (f" ≈ {fmt(value)}" if "/" in fmt_q(value) else ""),
    ]
    if q == 1:
        messages.append(f"Somme des {count} termes de {u(start)} à {u(target)} : q = 1, S = {count}·{fmt_q(first)} = {fmt_q(count * first)}")
    else:
        total = first * (1 - q ** count) / (1 - q)
        messages.append(
            f"Somme des {count} termes de {u(start)} à {u(target)} : S = premier terme·(1 - q^(nombre de termes))/(1 - q) "
            f"= {paren(first)}·(1 - {paren(q)}^{count})/(1 - {paren(q)}) = {fmt_q(total)}"
            + (f" ≈ {fmt(total)}" if "/" in fmt_q(total) else ""))

    # sens de variation : dépend du signe du premier terme ET de la raison
    if q < 0:
        messages.append("Sens de variation : q < 0, les termes changent de signe à chaque rang : la suite n'est pas monotone (elle est alternée).")
    elif q == 1:
        messages.append("Sens de variation : q = 1, la suite est constante.")
    else:
        grows = (q > 1) == (first > 0)
        messages.append(
            f"Sens de variation : {'q > 1' if q > 1 else '0 < q < 1'} et premier terme {'positif' if first > 0 else 'négatif'}, "
            f"la suite est strictement {'croissante' if grows else 'décroissante'}.")

    # limite
    if abs(q) < 1:
        messages += [
            "Limite : |q| < 1, donc qⁿ → 0 : la suite converge vers 0.",
            f"Somme de TOUS les termes (série géométrique) : S∞ = premier terme/(1 - q) = {paren(first)}/(1 - {paren(q)}) "
            f"= {fmt_q(first / (1 - q))}" + (f" ≈ {fmt(first / (1 - q))}" if "/" in fmt_q(first / (1 - q)) else ""),
        ]
    elif q == 1:
        messages.append(f"Limite : {fmt_q(first)} (suite constante).")
    elif q > 1:
        messages.append(f"Limite : q > 1, la suite tend vers {'+∞' if first > 0 else '-∞'} (elle diverge).")
    else:
        messages.append("Limite : q ≤ -1, la suite oscille sans se stabiliser : pas de limite (elle diverge).")
    return messages


def draw_sequence(start, first, step, kind, target):
    """Points (n ; uₙ) de start à max(target, start + 9), 40 points au plus."""
    last = min(max(target, start + 9), start + 39)
    ns = list(range(start, last + 1))
    if kind == "arithmétique":
        values = [float(first + (n - start) * step) for n in ns]
    else:
        values = [float(first) * float(step) ** (n - start) for n in ns]
    plt.axhline(0, color='black', linewidth=1)
    plt.scatter(ns, values, color='#2563eb', zorder=5, label=f"uₙ (suite {kind})")
    if target <= last:
        plt.scatter([target], [values[target - start]], color='red', s=70, zorder=6, label=f"{u(target)}")
    plt.gca().xaxis.set_major_locator(MaxNLocator(integer=True))   # n est un entier
    plt.xlabel("n")
    plt.ylabel("uₙ")
    plt.title(f"Suite {kind} : points (n ; uₙ)")
    if kind == "géométrique" and abs(step) > 1 and len(ns) > 12 and all(v > 0 for v in values):
        plt.yscale('log')
        plt.ylabel("uₙ (échelle logarithmique)")
    plt.legend()
    plt.grid(True, alpha=.4)


################### exercice 1 : reconnaître la suite ###################

def solve_identify(v):
    terms, start = v["terms"], v["start"]
    target = v["target"] if v["target"] is not None else start + 9
    if target < start:
        raise ValueError(f"L'indice demandé doit être au moins {start} (indice du premier terme).")
    first = terms[0]

    diffs = [b - a for a, b in zip(terms, terms[1:])]
    ratios = [b / a for a, b in zip(terms, terms[1:])] if all(t != 0 for t in terms) else None

    rows = [["n"] + [str(start + i) for i in range(len(terms))],
            [u("n")] + [fmt_q(t) for t in terms],
            [f"{u('n+1')} - {u('n')}"] + [fmt_q(d) for d in diffs] + [""]]
    if ratios:
        rows.append([f"{u('n+1')} / {u('n')}"] + [fmt_q(r) for r in ratios] + [""])
    messages = ["On calcule les différences et les quotients de deux termes consécutifs :", Table(rows)]

    arithmetic = len(set(diffs)) == 1
    geometric = ratios is not None and len(set(ratios)) == 1

    if arithmetic and geometric:     # suite constante non nulle
        messages.append(f"Différences constantes (0) ET quotients constants (1) : la suite est constante, "
                        f"à la fois arithmétique de raison r = 0 et géométrique de raison q = 1.")
        messages += arithmetic_results(start, first, Fraction(0), target)
        draw_sequence(start, first, Fraction(0), "arithmétique", target)
    elif arithmetic:
        r = diffs[0]
        messages.append(f"La différence {u('n+1')} - {u('n')} est toujours égale à {fmt_q(r)} : la suite est ARITHMÉTIQUE.")
        messages += arithmetic_results(start, first, r, target)
        draw_sequence(start, first, r, "arithmétique", target)
    elif geometric:
        q = ratios[0]
        messages.append(f"Le quotient {u('n+1')} / {u('n')} est toujours égal à {fmt_q(q)} : la suite est GÉOMÉTRIQUE.")
        messages += geometric_results(start, first, q, target)
        draw_sequence(start, first, q, "géométrique", target)
    else:
        why = "les quotients ne sont pas tous égaux" if ratios else "un terme est nul (pas de quotient possible)"
        messages += [
            "Les différences ne sont pas toutes égales : la suite n'est pas arithmétique.",
            f"Pour la géométrique : {why} : la suite n'est pas géométrique.",
            "Conclusion : la suite n'est ni arithmétique ni géométrique (vérifie les termes, ou il s'agit d'un autre type de suite).",
        ]
    return messages


################### exercice 2 : raison à partir de deux termes ###################

def exact_root(x, k):
    """Racine k-ième réelle positive de la fraction x > 0 : exacte si possible, sinon None."""
    def int_root(n):
        r = round(n ** (1 / k))
        for c in (r - 1, r, r + 1):
            if c >= 0 and c ** k == n:
                return c
        return None
    num, den = int_root(x.numerator), int_root(x.denominator)
    return Fraction(num, den) if num is not None and den is not None else None


def solve_two_terms(v):
    (p, up), (q_index, uq) = v["a"], v["b"]
    if p == q_index:
        raise ValueError("Les deux termes doivent avoir des indices différents.")
    if p > q_index:
        (p, up), (q_index, uq) = (q_index, uq), (p, up)
    k = q_index - p
    start = v["start"]
    if p < start:
        raise ValueError(f"L'indice {p} est plus petit que l'indice du premier terme ({start}).")
    target = v["target"] if v["target"] is not None else start + 9

    if v["kind"] == "Arithmétique":
        r = (uq - up) / k
        first = up - (p - start) * r
        messages = [
            f"Suite arithmétique : {u(q_index)} = {u(p)} + ({q_index} - {p})·r",
            f"donc r = ({u(q_index)} - {u(p)}) / {k} = ({fmt_q(uq)} - {paren(up)}) / {k} = {fmt_q(r)}",
            f"Premier terme : {u(start)} = {u(p)} - ({p} - {start})·r = {fmt_q(first)}" if p != start
            else f"Premier terme : {u(start)} = {fmt_q(first)}",
        ]
        messages += arithmetic_results(start, first, r, max(target, start))
        draw_sequence(start, first, r, "arithmétique", max(target, start))
        return messages

    # géométrique : uq = up · q^k  =>  q^k = uq / up
    if up == 0 or uq == 0:
        raise ValueError("Dans une suite géométrique (de raison non nulle), aucun terme n'est nul.")
    ratio = uq / up
    messages = [f"Suite géométrique : {u(q_index)} = {u(p)}·q^{k}",
                f"donc q^{k} = {u(q_index)} / {u(p)} = {fmt_q(uq)} / {paren(up)} = {fmt_q(ratio)}"]
    if k % 2 == 0 and ratio < 0:
        raise ValueError(f"q^{k} = {fmt_q(ratio)} < 0 est impossible avec un exposant pair : "
                         "aucune suite géométrique réelle ne passe par ces deux termes.")
    root = exact_root(abs(ratio), k)
    magnitude = root if root is not None else Fraction(abs(ratio)) ** Fraction(1, k)   # float si pas exacte
    if k % 2:      # exposant impair : une seule raison, du signe du quotient
        candidates = [magnitude if ratio > 0 else -magnitude]
        messages.append(f"Exposant impair : une seule solution, q = {'' if ratio > 0 else '-'}racine {k}e de {fmt_q(abs(ratio))} = "
                        f"{fmt_q(candidates[0]) if root is not None else fmt(candidates[0])}")
    else:          # exposant pair : deux raisons opposées
        candidates = [magnitude, -magnitude]
        shown = fmt_q(magnitude) if root is not None else fmt(magnitude)
        messages.append(f"Exposant pair : deux solutions opposées, q = {shown} ou q = -{shown}. "
                        "Les deux suites passent par les termes donnés.")
    if root is None:
        messages.append("(La raison n'est pas un nombre rationnel : valeurs arrondies.)")

    for i, q in enumerate(candidates):
        q = Fraction(q).limit_denominator(10**6) if root is None else q
        first = up / q ** (p - start)
        messages.append(f"── Avec q = {fmt_q(q)} : premier terme {u(start)} = "
                        + (f"{u(p)} / q^{p - start} = {fmt_q(first)}" if p != start else fmt_q(first)))
        messages += geometric_results(start, first, q, max(target, start))
        if i == 0:
            draw_sequence(start, first, q, "géométrique", max(target, start))
    return messages


################### catalogue ###################

START_OPTIONS = ["Premier terme u₁", "Premier terme u₀"]


def with_start(solve):
    """Convertit le choix « Premier terme u₁ / u₀ » en indice 1 / 0 avant d'appeler l'exercice."""
    return lambda v: solve({**v, "start": 1 if v["start"].endswith("₁") else 0})


EXERCISES = [
    Exercise("suite-reconnaitre", "Suite arithmétique ou géométrique ?", "5e-6e", [
        Field("terms", "Termes consécutifs de la suite", parse_terms, "3 ; 6 ; 12 ; 24"),
        Field("start", "Indice du premier terme donné", options=START_OPTIONS),
        Field("target", "Calculer jusqu'au terme d'indice n =", parse_index, "10", required=False),
    ], with_start(solve_identify),
        "Reconnaît le type de suite, calcule la raison et en déduit le terme général, uₙ, la somme, "
        "le sens de variation, la limite et le graphe."),
    Exercise("suite-deux-termes", "Raison à partir de deux termes", "5e-6e", [
        Field("kind", "Type de suite", options=["Géométrique", "Arithmétique"]),
        Field("a", "Un terme connu (indice ; valeur)", parse_index_value, "2 ; 12"),
        Field("b", "Un autre terme connu (indice ; valeur)", parse_index_value, "5 ; 96"),
        Field("start", "Indice du premier terme", options=START_OPTIONS),
        Field("target", "Calculer jusqu'au terme d'indice n =", parse_index, "10", required=False),
    ], with_start(solve_two_terms),
        "Ex. : u₂ = 12 et u₅ = 96 dans une suite géométrique : q³ = 8 donc q = 2. "
        "En déduit ensuite le premier terme, le terme général, la somme, les variations et la limite."),
]
