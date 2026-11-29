"""Géométrie analytique : droites et cercles dans un repère.

Convention pour une droite : un couple (slope, intercept)
  - droite normale     : y = slope * x + intercept
  - droite horizontale : slope == 0, y = intercept
  - droite verticale   : slope is None, x = intercept
"""
import math
from fractions import Fraction

import matplotlib.pyplot as plt
import numpy as np

from .commun import (Exercise, Field, finish_graph, fmt, fmt_point, format_terms, mark,
                     parse_number, parse_point, parse_positive, start_graph, to_fraction)


################### droites ###################

def format_line(slope, intercept):
    """Équation lisible : 'x = 3', 'y = -2', 'y = (2/3)x - 1'."""
    if slope is None:
        return f"x = {fmt(intercept) if isinstance(intercept, float) else intercept}"
    return "y = " + format_terms([(slope, "x"), (intercept, "")])

def compute_line(x1, y1, x2, y2):
    """Droite passant par deux points."""
    x1, y1, x2, y2 = (to_fraction(v) for v in (x1, y1, x2, y2))
    if x1 == x2 and y1 == y2:
        raise ValueError("Les deux points sont confondus : une infinité de droites passe par ce point.")
    if x2 == x1:
        return None, x1
    if y2 == y1:
        return Fraction(0), y1
    slope = (y2 - y1) / (x2 - x1)
    return slope, y1 - slope * x1

def compute_parallel_line(slope, x, y):
    x, y = to_fraction(x), to_fraction(y)
    if slope is None:
        return None, x
    if slope == 0:
        return Fraction(0), y
    return slope, y - slope * x

def compute_perpendicular_line(slope, x, y):
    x, y = to_fraction(x), to_fraction(y)
    if slope is None:
        return Fraction(0), y
    if slope == 0:
        return None, x
    perp_slope = -1 / slope
    return perp_slope, y - perp_slope * x

def point_of_intersection(slope1, intercept1, slope2, intercept2):
    """Point d'intersection (floats) de deux droites ; ValueError si elles sont parallèles."""
    if slope1 is None and slope2 is None:
        raise ValueError("Les deux droites sont verticales : pas d'intersection.")
    if slope1 == 0 and slope2 == 0:
        raise ValueError("Les deux droites sont horizontales : pas d'intersection.")
    if slope1 is None:
        x = float(intercept1)
        return x, float(slope2) * x + float(intercept2)
    if slope2 is None:
        x = float(intercept2)
        return x, float(slope1) * x + float(intercept1)
    if slope1 == slope2:
        raise ValueError("Les droites sont parallèles : pas d'intersection.")
    x = (float(intercept2) - float(intercept1)) / (float(slope1) - float(slope2))
    return x, float(slope1) * x + float(intercept1)

def compute_distance(x1, y1, x2, y2):
    """Distance entre deux points, arrondie à 2 décimales."""
    return round(math.hypot(x2 - x1, y2 - y1), 2)

def compute_line_point_distance(slope, intercept, x0, y0):
    if slope is None:
        return abs(x0 - float(intercept))
    if slope == 0:
        return abs(y0 - float(intercept))
    return abs(float(slope) * x0 - y0 + float(intercept)) / math.hypot(float(slope), 1)


################### cercles ###################

def circle_from_3_points(x1, y1, x2, y2, x3, y3):
    """Centre et rayon du cercle passant par 3 points (intersection de deux médiatrices)."""
    if (x2 - x1) * (y3 - y1) - (y2 - y1) * (x3 - x1) == 0:
        raise ValueError("Les 3 points sont alignés (ou confondus) : aucun cercle ne passe par ces points.")
    slope1, _ = compute_line(x1, y1, x2, y2)
    bisector1 = compute_perpendicular_line(slope1, (x1 + x2) / 2, (y1 + y2) / 2)
    slope2, _ = compute_line(x2, y2, x3, y3)
    bisector2 = compute_perpendicular_line(slope2, (x2 + x3) / 2, (y2 + y3) / 2)
    xc, yc = point_of_intersection(*bisector1, *bisector2)
    return xc, yc, compute_distance(xc, yc, x1, y1)

def line_circle_intersection(slope, intercept, xc, yc, radius):
    """Renvoie (position, distance, points) avec position 'tangent', 'secant' ou 'none'."""
    distance = compute_line_point_distance(slope, intercept, xc, yc)
    # tolérance : les flottants ne sont presque jamais exactement égaux (rayon saisi 1.41421356 pour √2)
    if math.isclose(distance, radius, rel_tol=1e-6, abs_tol=1e-9):
        position = "tangent"
    elif distance < radius:
        position = "secant"
    else:
        return "none", distance, []

    if slope is None:
        x = float(intercept)
        h = 0.0 if position == "tangent" else math.sqrt(radius**2 - (x - xc)**2)
        points = [(x, yc + h), (x, yc - h)]
    elif slope == 0:
        y = float(intercept)
        h = 0.0 if position == "tangent" else math.sqrt(radius**2 - (y - yc)**2)
        points = [(xc + h, y), (xc - h, y)]
    else:                               # (1 + m²)x² + 2(m(b - yc) - xc)x + xc² + (b - yc)² - r² = 0
        m, b = float(slope), float(intercept)
        a_, b_, c_ = m**2 + 1, 2 * (m * (b - yc) - xc), xc**2 + (b - yc)**2 - radius**2
        h = 0.0 if position == "tangent" else math.sqrt(b_**2 - 4 * a_ * c_)
        points = [(x, m * x + b) for x in ((-b_ + h) / (2 * a_), (-b_ - h) / (2 * a_))]
    return position, distance, points[:1] if position == "tangent" else points


################### tracé ###################

def draw_line(slope, intercept, color, label=None, x_range=(-10, 10)):
    if label is None:
        label = format_line(slope, intercept)
    if slope is None:
        plt.axvline(x=float(intercept), color=color, linestyle='--', label=label)
    elif slope == 0:
        plt.axhline(y=float(intercept), color=color, linestyle='--', label=label)
    else:
        x = np.linspace(x_range[0], x_range[1], 100)
        plt.plot(x, float(slope) * x + float(intercept), color=color, label=label)

def draw_circle(xc, yc, radius, color='blue'):
    plt.gca().add_artist(plt.Circle((xc, yc), radius, color=color, fill=False, label='Cercle'))

def x_range_around(*xs, margin=10):
    return min(xs) - margin, max(xs) + margin


################### exercices ###################

def parallel_and_perpendicular(slope, intercept, X, Y, x_range):
    draw_line(slope, intercept, 'blue', x_range=x_range)
    parallel = compute_parallel_line(slope, X, Y)
    perpendicular = compute_perpendicular_line(slope, X, Y)
    draw_line(*parallel, 'red', x_range=x_range)
    draw_line(*perpendicular, 'green', x_range=x_range)

    X4, Y4 = point_of_intersection(slope, intercept, *perpendicular)
    mark(X, Y, label='Point')
    mark(X4, Y4, color='brown', label='Projection sur la droite')
    finish_graph()
    return [
        f"Parallèle passant par {fmt_point(X, Y)} : {format_line(*parallel)}",
        f"Perpendiculaire passant par {fmt_point(X, Y)} : {format_line(*perpendicular)}",
        f"Projection du point sur la droite : {fmt_point(X4, Y4)}",
        f"Distance entre le point et la droite : {compute_distance(X, Y, X4, Y4)}",
    ]

def show_circle(Xc, Yc, radius, points):
    start_graph()
    draw_circle(Xc, Yc, radius)
    mark(Xc, Yc, color='red', label='Centre')
    for x, y in points:
        mark(x, y, color='green')
    finish_graph(view=(Xc - radius - 5, Xc + radius + 5, Yc - radius - 5, Yc + radius + 5))

def circle_equation(Xc, Yc, radius):
    """(x - 1)² + (y + 2)² = 5² ; x² si la coordonnée du centre est nulle."""
    def square(var, c):
        if round(c, 4) == 0:
            return f"{var}²"
        return f"({var} {'-' if c > 0 else '+'} {fmt(abs(c))})²"
    return f"{square('x', Xc)} + {square('y', Yc)} = {fmt(radius)}²"

def solve_three_points(v):
    (X1, Y1), (X2, Y2), (X3, Y3) = v["p1"], v["p2"], v["p3"]
    slope, intercept = compute_line(X1, Y1, X2, Y2)
    start_graph()
    plt.scatter([X1, X2], [Y1, Y2], color='blue', s=40)
    return ([f"Droite passant par {fmt_point(X1, Y1)} et {fmt_point(X2, Y2)} : {format_line(slope, intercept)}"]
            + parallel_and_perpendicular(slope, intercept, X3, Y3, x_range_around(X1, X2, X3)))

def solve_one_line_one_point(v):
    X, Y = v["p"]
    start_graph()
    return parallel_and_perpendicular(v["m"], v["b"], X, Y, x_range_around(X))

def solve_two_lines_one_point(v):
    line1, line2 = (v["m1"], v["b1"]), (v["m2"], v["b2"])
    X, Y = v["p"]
    X4, Y4 = point_of_intersection(*line1, *line2)

    start_graph()
    x_range = x_range_around(X, X4)
    draw_line(*line1, 'blue', x_range=x_range)
    draw_line(*line2, 'red', x_range=x_range)
    mark(X, Y, label='Point')
    mark(X4, Y4, color='brown', label='Intersection')
    finish_graph()
    return [
        f"Intersection des deux droites : {fmt_point(X4, Y4)}",
        f"Distance entre le point et la première droite : {fmt(compute_line_point_distance(*line1, X, Y))}",
        f"Distance entre le point et la seconde droite : {fmt(compute_line_point_distance(*line2, X, Y))}",
        f"Distance entre le point et l'intersection : {compute_distance(X, Y, X4, Y4)}",
    ]

def solve_circle_center_point(v):
    (Xc, Yc), (Xp, Yp) = v["c"], v["p"]
    if (Xc, Yc) == (Xp, Yp):
        raise ValueError("Le point est confondu avec le centre : le rayon serait nul.")
    radius = compute_distance(Xc, Yc, Xp, Yp)
    show_circle(Xc, Yc, radius, [(Xp, Yp)])
    return [f"Rayon du cercle : {fmt(radius)}", f"Équation : {circle_equation(Xc, Yc, radius)}"]

def solve_circle_3_points(v):
    points = [v["p1"], v["p2"], v["p3"]]
    Xc, Yc, radius = circle_from_3_points(*points[0], *points[1], *points[2])
    show_circle(Xc, Yc, radius, points)
    return [f"Centre du cercle : {fmt_point(Xc, Yc)}", f"Rayon du cercle : {fmt(radius)}",
            f"Équation : {circle_equation(Xc, Yc, radius)}"]

def solve_line_circle(v):
    slope, intercept, (Xc, Yc), radius = v["m"], v["b"], v["c"], v["r"]
    position, distance, points = line_circle_intersection(slope, intercept, Xc, Yc, radius)

    messages = [f"Distance entre le centre du cercle et la droite : {fmt(distance)}"]
    if position == "tangent":
        messages += ["La droite est tangente au cercle.", f"Point de tangence : {fmt_point(*points[0])}"]
    elif position == "secant":
        messages += ["La droite est sécante au cercle.",
                     f"Points d'intersection : {fmt_point(*points[0])} et {fmt_point(*points[1])}"]
    else:
        messages.append("La droite ne touche pas le cercle.")

    start_graph()
    draw_line(slope, intercept, 'blue', x_range=x_range_around(Xc, margin=radius + 10))
    draw_circle(Xc, Yc, radius, color='red')
    mark(Xc, Yc, color='green', label='Centre')
    for px, py in points:
        mark(px, py, color='brown')
    finish_graph(view=(Xc - radius - 10, Xc + radius + 10, Yc - radius - 10, Yc + radius + 10))
    return messages


EXERCISES = [
    Exercise("3points", "Droite par 2 points, parallèle et perpendiculaire", "4e", [
        Field("p1", "Premier point de la droite (x, y)", parse_point, "0, 1"),
        Field("p2", "Second point de la droite (x, y)", parse_point, "2, 3"),
        Field("p3", "Point supplémentaire (x, y)", parse_point, "4, 0"),
    ], solve_three_points,
        "Équation de la droite passant par 2 points, puis parallèle et perpendiculaire par un 3e point."),
    Exercise("droite-point", "1 droite, 1 point", "4e", [
        Field("m", "Pente de la droite", parse_number, "2/3"),
        Field("b", "Ordonnée à l'origine", parse_number, "1"),
        Field("p", "Point (x, y)", parse_point, "3, -1"),
    ], solve_one_line_one_point, "Parallèle, perpendiculaire et distance d'un point à une droite y = mx + p."),
    Exercise("2droites-point", "2 droites, 1 point", "4e", [
        Field("m1", "Pente de la première droite", parse_number, "1"),
        Field("b1", "Ordonnée à l'origine de la première droite", parse_number, "0"),
        Field("m2", "Pente de la seconde droite", parse_number, "-1"),
        Field("b2", "Ordonnée à l'origine de la seconde droite", parse_number, "4"),
        Field("p", "Point (x, y)", parse_point, "0, 4"),
    ], solve_two_lines_one_point, "Intersection de deux droites et distances d'un point à chacune."),
    Exercise("cercle-centre", "Cercle : centre et un point", "5e", [
        Field("c", "Centre du cercle (x, y)", parse_point, "0, 0"),
        Field("p", "Point du cercle (x, y)", parse_point, "3, 4"),
    ], solve_circle_center_point, "Rayon et équation du cercle."),
    Exercise("cercle-3points", "Cercle passant par 3 points", "5e", [
        Field("p1", "Premier point du cercle (x, y)", parse_point, "1, 0"),
        Field("p2", "Deuxième point du cercle (x, y)", parse_point, "-1, 0"),
        Field("p3", "Troisième point du cercle (x, y)", parse_point, "0, 1"),
    ], solve_circle_3_points, "Centre (intersection des médiatrices), rayon et équation."),
    Exercise("droite-cercle", "Position d'une droite et d'un cercle", "5e", [
        Field("m", "Pente de la droite", parse_number, "1"),
        Field("b", "Ordonnée à l'origine", parse_number, "2"),
        Field("c", "Centre du cercle (x, y)", parse_point, "0, 0"),
        Field("r", "Rayon du cercle", parse_positive, "1.41421356"),
    ], solve_line_circle, "Tangente, sécante ou extérieure ? Points de contact."),
]
