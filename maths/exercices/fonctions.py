"""Fonctions : étude de la fonction du 2e degré."""
import matplotlib.pyplot as plt
import numpy as np

from .commun import (Exercise, Field, finish_graph, fmt_point, fmt_q, interval_table, mark, paren,
                     signs_between, start_graph)
from .polynomes import coef_prefix, degree, linear_factor, parse_polynomial, poly_eval, poly_format, quadratic_roots


def canonical_form(a, alpha, beta):
    """a(x - α)² + β"""
    inner = "x²" if alpha == 0 else f"(x {'-' if alpha > 0 else '+'} {fmt_q(abs(alpha))})²"
    text = coef_prefix(a) + inner
    if beta != 0:
        text += f" {'+' if beta > 0 else '-'} {fmt_q(abs(beta))}"
    return text

def solve_quadratic_function(v):
    p = v["f"]
    if degree(p) != 2:
        raise ValueError("f doit être une fonction du 2e degré : f(x) = ax² + bx + c avec a ≠ 0.")
    c, b, a = p
    delta, roots = quadratic_roots(a, b, c)
    alpha = -b / (2 * a)
    beta = poly_eval(p, alpha)
    up = a > 0

    messages = [
        f"f(x) = {poly_format(p)}   (a = {fmt_q(a)} ; b = {fmt_q(b)} ; c = {fmt_q(c)})",
        f"a {'>' if up else '<'} 0 : parabole tournée vers le {'haut' if up else 'bas'} (la fonction admet un {'minimum' if up else 'maximum'}).",
        f"Sommet S = (-b/2a ; f(-b/2a)) = {fmt_point(alpha, beta)}",
        f"Axe de symétrie : x = {fmt_q(alpha)}",
        f"Ordonnée à l'origine : f(0) = {fmt_q(c)}",
        f"Forme canonique : f(x) = {canonical_form(a, alpha, beta)}",
        f"Δ = {paren(b)}² - 4·{paren(a)}·{paren(c)} = {fmt_q(delta)}",
    ]
    if not roots:
        messages.append("Δ < 0 : pas de zéro, la parabole ne coupe pas l'axe des x.")
    elif len(roots) == 1:
        messages += [f"Δ = 0 : un zéro double x = {roots[0].display} (le sommet est sur l'axe des x).",
                     f"Forme factorisée : f(x) = {coef_prefix(a)}{linear_factor(roots[0], 2)}"]
    else:
        messages += [f"Δ > 0 : deux zéros x₁ = {roots[0].display} et x₂ = {roots[1].display}",
                     f"Forme factorisée : f(x) = {coef_prefix(a)}{linear_factor(roots[0])}{linear_factor(roots[1])}"]
    messages.append(f"Ensemble image : {'[' + fmt_q(beta) + ' ; +∞[' if up else ']-∞ ; ' + fmt_q(beta) + ']'}")

    # tableau de signes de f
    signs = signs_between(lambda x: float(poly_eval(p, x)), [r.value for r in roots])
    messages.append("Tableau de signes :")
    messages.append(interval_table([r.label for r in roots], [("f(x)", signs, ["0"] * len(roots), "", "")]))

    # tableau de variations : décroissante puis croissante si a > 0 (et inversement)
    arrows = ["↘", "↗"] if up else ["↗", "↘"]
    messages.append("Tableau de variations :")
    messages.append(interval_table([fmt_q(alpha)], [
        ("f(x)", arrows, [f"{fmt_q(beta)} ({'min' if up else 'max'})"], "+∞" if up else "-∞", "+∞" if up else "-∞"),
    ]))

    # graphe
    xv = float(alpha)
    half_width = max([4.0] + [abs(r.value - xv) + 2 for r in roots])
    xs = np.linspace(xv - half_width, xv + half_width, 400)
    start_graph()
    plt.plot(xs, [float(poly_eval(p, x)) for x in xs], color='blue', label=f"f(x) = {poly_format(p)}")
    plt.axvline(xv, color='gray', linestyle=':', label=f"Axe x = {fmt_q(alpha)}")
    mark(alpha, beta, f"S {fmt_point(alpha, beta)}", color='green')
    mark(0, c, color='purple')
    for r in roots:
        mark(r.value, 0, r.label, color='red')
    finish_graph(equal=False)
    return messages


EXERCISES = [
    Exercise("fonction-2e-degre", "Fonction du 2e degré", "4e", [
        Field("f", "f(x) =", parse_polynomial, "x² - 2x - 3"),
    ], solve_quadratic_function,
        "Sommet, axe, zéros, formes canonique et factorisée, tableaux de signes et de variations."),
]
