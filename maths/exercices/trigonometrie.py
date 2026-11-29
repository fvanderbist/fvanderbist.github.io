"""Trigonométrie : résolution du triangle rectangle."""
import math

import matplotlib.pyplot as plt

from .commun import Exercise, Field, finish_graph, fmt, parse_number


def parse_angle(text):
    value = float(parse_number(text))
    if not 0 < value < 90:
        raise ValueError("Angle aigu attendu (entre 0° et 90°)")
    return value

def parse_side(text):
    value = float(parse_number(text))
    if value <= 0:
        raise ValueError("Longueur strictement positive attendue")
    return value

def solve_right_triangle(v):
    """Triangle ABC rectangle en C : cathètes a = BC et b = AC, hypoténuse c = AB, α = angle en A."""
    a, b, c, alpha = v["a"], v["b"], v["c"], v["alpha"]
    given = [name for name, value in (("a", a), ("b", b), ("c", c), ("α", alpha)) if value is not None]
    if len(given) != 2:
        raise ValueError("Remplis exactement 2 données (dont au moins une longueur).")
    if alpha is not None and a is None and b is None and c is None:
        raise ValueError("Il faut au moins une longueur.")

    method = []
    if alpha is None:                                     # deux côtés connus
        if c is None:
            c = math.hypot(a, b)
            method.append("Pythagore : c² = a² + b²")
        else:
            known = a if a is not None else b
            if known >= c:
                raise ValueError("L'hypoténuse c doit être plus grande que chaque cathète.")
            other = math.sqrt(c**2 - known**2)
            a, b = (known, other) if a is not None else (other, known)
            method.append("Pythagore : " + ("b² = c² - a²" if given[0] == "a" else "a² = c² - b²"))
        alpha = math.degrees(math.atan2(a, b))
        method.append("tan α = a / b")
    else:                                                 # un côté + l'angle α
        t = math.radians(alpha)
        if a is not None:
            c, b = a / math.sin(t), a / math.tan(t)
            method.append("sin α = a / c  et  tan α = a / b")
        elif b is not None:
            a, c = b * math.tan(t), b / math.cos(t)
            method.append("tan α = a / b  et  cos α = b / c")
        else:
            a, b = c * math.sin(t), c * math.cos(t)
            method.append("sin α = a / c  et  cos α = b / c")
    beta = 90 - alpha

    messages = [
        "Triangle ABC rectangle en C (a = BC, b = AC : cathètes ; c = AB : hypoténuse ; α en A, β en B).",
        "Formules utilisées : " + " ; ".join(method),
        f"a = {fmt(a)} ; b = {fmt(b)} ; c = {fmt(c)}",
        f"α = {fmt(alpha)}° ; β = 90° - α = {fmt(beta)}°",
        f"sin α = {fmt(a / c)} ; cos α = {fmt(b / c)} ; tan α = {fmt(a / b)}",
        f"Périmètre = {fmt(a + b + c)} ; aire = a·b/2 = {fmt(a * b / 2)}",
    ]

    # dessin : C à l'origine, A sur l'axe horizontal, B sur l'axe vertical
    A, B, C = (b, 0), (0, a), (0, 0)
    plt.fill([A[0], B[0], C[0]], [A[1], B[1], C[1]], color='#cfe0ff', edgecolor='blue', linewidth=2)
    size = min(a, b) * 0.1                                # petit carré de l'angle droit
    plt.plot([size, size, 0], [0, size, size], color='blue', linewidth=1)
    offset = max(a, b) * 0.04
    for name, (x, y), (dx, dy) in (("A", A, (1, -1)), ("B", B, (-1, 1)), ("C", C, (-1, -1))):
        plt.annotate(name, (x + dx * offset, y + dy * offset), ha='center', va='center', fontsize=12, weight='bold')
    plt.annotate(f"a = {fmt(a, 2)}", (-offset, a / 2), ha='right', va='center')
    plt.annotate(f"b = {fmt(b, 2)}", (b / 2, -offset), ha='center', va='top')
    plt.annotate(f"c = {fmt(c, 2)}", (b / 2 + offset, a / 2 + offset), ha='left', va='bottom')
    plt.annotate(f"α = {fmt(alpha, 2)}°", (b - offset * 4, offset), ha='right', va='bottom', color='darkred')
    plt.axis('off')
    finish_graph()
    plt.grid(False)
    return messages


EXERCISES = [
    Exercise("triangle-rectangle", "Triangle rectangle", "3e", [
        Field("a", "Cathète a = BC (opposée à α)", parse_side, "3", required=False),
        Field("b", "Cathète b = AC (adjacente à α)", parse_side, "4", required=False),
        Field("c", "Hypoténuse c = AB", parse_side, "", required=False),
        Field("alpha", "Angle α en A (en degrés)", parse_angle, "", required=False),
    ], solve_right_triangle,
        "Remplis 2 données (dont une longueur) : Pythagore et sin/cos/tan donnent le reste."),
]
