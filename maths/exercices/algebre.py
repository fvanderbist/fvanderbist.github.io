"""Algèbre : équation du 2e degré, système de 2 équations à 2 inconnues."""
import re
from fractions import Fraction

import matplotlib.pyplot as plt
import numpy as np

from .commun import Exercise, Field, finish_graph, fmt_point, fmt_q, format_terms, mark, paren, start_graph
from .geometrie import draw_line
from .polynomes import coef_prefix, degree, linear_factor, parse_equation, poly_eval, poly_format, quadratic_roots


################### équation du 2e degré ###################

def solve_quadratic_equation(v):
    p = v["eq"]
    if degree(p) != 2:
        raise ValueError("Ce n'est pas une équation du 2e degré (le terme en x² doit être présent, sans x³...).")
    c, b, a = p
    delta, roots = quadratic_roots(a, b, c)

    messages = [
        f"Forme ax² + bx + c = 0 : {poly_format(p)} = 0   (a = {fmt_q(a)} ; b = {fmt_q(b)} ; c = {fmt_q(c)})",
        f"Δ = b² - 4ac = {paren(b)}² - 4·{paren(a)}·{paren(c)} = {fmt_q(delta)}",
    ]
    if delta < 0:
        messages += ["Δ < 0 : pas de solution réelle.", "S = ∅",
                     "Pas de factorisation possible dans ℝ."]
    elif delta == 0:
        x0 = roots[0]
        messages += ["Δ = 0 : une solution (double) x = -b/2a.",
                     f"x = {x0.display}", f"S = {{{x0.label}}}",
                     f"Forme factorisée : {coef_prefix(a)}{linear_factor(x0, 2)}"]
    else:
        x1, x2 = roots
        messages += ["Δ > 0 : deux solutions distinctes x = (-b ± √Δ)/2a.",
                     f"x₁ = {x1.display}", f"x₂ = {x2.display}",
                     f"S = {{{x1.label} ; {x2.label}}}",
                     f"Somme des solutions : -b/a = {fmt_q(-b / a)} ; produit : c/a = {fmt_q(c / a)}",
                     f"Forme factorisée : {coef_prefix(a)}{linear_factor(x1)}{linear_factor(x2)}"]

    # graphe de la parabole y = ax² + bx + c
    xv = float(-b / (2 * a))
    half_width = max([4.0] + [abs(r.value - xv) + 2 for r in roots])
    xs = np.linspace(xv - half_width, xv + half_width, 400)
    start_graph()
    plt.plot(xs, [float(poly_eval(p, x)) for x in xs], color='blue', label=f"y = {poly_format(p)}")
    for r in roots:
        mark(r.value, 0, r.label, color='red')
    finish_graph(equal=False)
    return messages


################### système 2×2 ###################

_LINEAR_TERM = re.compile(r"([+-]?)(\d+(?:[./]\d+)?)?\*?([xy]?)")

def _parse_linear_side(text):
    coefficients = {"x": Fraction(0), "y": Fraction(0), "": Fraction(0)}
    text = re.sub(r"\(([0-9./]+)\)", r"\1", text)
    terms = re.findall(r"[+-]?[^+-]+", text)
    if not terms:
        raise ValueError
    for term in terms:
        m = _LINEAR_TERM.fullmatch(term)
        if not m or not (m.group(2) or m.group(3)):
            raise ValueError
        coef = Fraction(m.group(2)) if m.group(2) else Fraction(1)
        coefficients[m.group(3)] += -coef if m.group(1) == "-" else coef
    return coefficients

def parse_linear_equation(text):
    """'2x + 3y = 7' -> (a, b, c) tels que ax + by = c."""
    t = text.lower().replace(" ", "").replace(",", ".")
    try:
        if t.count("=") != 1:
            raise ValueError
        left, right = (_parse_linear_side(side) for side in t.split("="))
    except (ValueError, ZeroDivisionError):
        raise ValueError("Format attendu : 2x + 3y = 7") from None
    a, b, c = left["x"] - right["x"], left["y"] - right["y"], right[""] - left[""]
    if a == 0 and b == 0:
        raise ValueError("L'équation doit contenir x ou y")
    return a, b, c

def format_linear(a, b, c):
    return f"{format_terms([(a, 'x'), (b, 'y')])} = {fmt_q(c)}"

def as_line(a, b, c):
    """ax + by = c -> (pente, ordonnée à l'origine) ; droite verticale si b = 0."""
    return (None, c / a) if b == 0 else (-a / b, c / b)

def solve_system(v):
    (a1, b1, c1), (a2, b2, c2) = v["e1"], v["e2"]
    D = a1 * b2 - a2 * b1
    Dx = c1 * b2 - c2 * b1
    Dy = a1 * c2 - a2 * c1

    messages = [f"Système : {format_linear(a1, b1, c1)}  et  {format_linear(a2, b2, c2)}",
                f"Déterminant D = a₁b₂ - a₂b₁ = {paren(a1)}·{paren(b2)} - {paren(a2)}·{paren(b1)} = {fmt_q(D)}"]
    solution = None
    if D != 0:
        x, y = Dx / D, Dy / D
        solution = (x, y)
        messages += [f"Dx = {fmt_q(Dx)} ; Dy = {fmt_q(Dy)}  (méthode de Cramer : x = Dx/D, y = Dy/D)",
                     f"Solution unique : x = {fmt_q(x)} ; y = {fmt_q(y)}",
                     f"S = {{{fmt_point(x, y)}}}",
                     "Les deux droites sont sécantes en ce point."]
    elif Dx == 0 and Dy == 0:
        messages += ["D = 0 et les équations sont proportionnelles : infinité de solutions.",
                     "Les deux droites sont confondues (système indéterminé)."]
    else:
        messages += ["D = 0 mais les équations ne sont pas proportionnelles : aucune solution.",
                     "S = ∅ : les deux droites sont parallèles distinctes (système impossible)."]

    center = float(solution[0]) if solution else 0.0
    x_range = (center - 8, center + 8)
    start_graph()
    draw_line(*as_line(a1, b1, c1), 'blue', label=format_linear(a1, b1, c1), x_range=x_range)
    draw_line(*as_line(a2, b2, c2), 'red', label=format_linear(a2, b2, c2), x_range=x_range)
    if solution:
        mark(*solution, fmt_point(*solution), color='brown')
    finish_graph(equal=False)
    return messages


EXERCISES = [
    Exercise("systeme", "Système de 2 équations à 2 inconnues", "3e", [
        Field("e1", "Première équation", parse_linear_equation, "2x + 3y = 7"),
        Field("e2", "Seconde équation", parse_linear_equation, "x - y = 1"),
    ], solve_system, "Résolution par les déterminants (Cramer) et interprétation graphique (2 droites)."),
    Exercise("equation-2e-degre", "Équation du 2e degré", "4e", [
        Field("eq", "Équation", parse_equation, "2x² - 3x + 1 = 0"),
    ], solve_quadratic_equation, "Discriminant, solutions exactes, somme et produit, forme factorisée."),
]
