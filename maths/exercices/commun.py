"""Outils communs à tous les exercices : description des champs, conversion des saisies,
mise en forme des nombres et tracé des graphes."""
import math
import re
from dataclasses import dataclass
from fractions import Fraction
from typing import Callable, Optional

import matplotlib.pyplot as plt


################### description des exercices ###################

@dataclass
class Field:
    """Champ de saisie d'un exercice."""
    name: str
    label: str
    parser: Optional[Callable] = None   # texte -> valeur, lève ValueError si invalide
    placeholder: str = ""               # exemple affiché (et utilisé par le bouton « exemple »)
    required: bool = True
    options: Optional[list] = None      # liste de choix -> menu déroulant

    def parse(self, text):
        text = (text or "").strip()
        if self.options:
            for option in self.options:
                if text.lower() == option.lower():
                    return option
            if text.isdigit() and 1 <= int(text) <= len(self.options):
                return self.options[int(text) - 1]
            raise ValueError("Choix possibles : " + ", ".join(self.options))
        if not text:
            if self.required:
                raise ValueError("Champ obligatoire")
            return None
        return self.parser(text)

@dataclass
class Exercise:
    key: str            # identifiant utilisé dans l'URL
    title: str
    level: str          # année(s) du secondaire : "3e", "4e", "5e"
    fields: list
    solve: Callable     # dict des valeurs -> liste de résultats (str ou Table) ; dessine sur la figure courante
    help: str = ""
    packages: tuple = ()    # paquets Pyodide supplémentaires (ex. ("sympy",)), chargés à la 1re utilisation

@dataclass
class Table:
    """Tableau de résultats (tableau de signes, de variations, d'effectifs...)."""
    rows: list          # liste de lignes (listes de str) ; la première colonne contient les intitulés

    def text(self):
        widths = [max(len(row[i]) for row in self.rows) for i in range(len(self.rows[0]))]
        return "\n".join(" │ ".join(cell.center(w) for cell, w in zip(row, widths)) for row in self.rows)


################### conversion des saisies ###################

def to_fraction(v):
    """Conversion exacte en Fraction : Fraction(str(0.1)) = 1/10, alors que Fraction(0.1) = 3602879701896397/36028797018963968."""
    if isinstance(v, float):
        return Fraction(str(v))
    return Fraction(v)

def parse_number(text):
    """Entier, décimal (virgule ou point) ou fraction -> Fraction exacte."""
    t = text.strip().replace(" ", "").replace(",", ".")
    try:
        return Fraction(t)
    except (ValueError, ZeroDivisionError):
        raise ValueError("Nombre attendu (ex. 2 ; -0,5 ; 2/3)") from None

def parse_positive(text):
    value = parse_number(text)
    if value <= 0:
        raise ValueError("Nombre strictement positif attendu")
    return float(value)


def parse_point(text):
    """'1.5, -2', '(1,5 ; -2)' ou '1/3, 2' -> (1.5, -2.0)"""
    t = text.strip().strip("()[]")
    parts = [p.replace(",", ".") for p in t.split(";")] if ";" in t else t.split(",")
    try:
        x, y = (float(Fraction(p.strip())) for p in parts)
        return x, y
    except (ValueError, ZeroDivisionError):
        raise ValueError("Format attendu : x, y (ex. 1.5, -2) ou x ; y (ex. 1,5 ; -2)") from None

def parse_list(text):
    """Série de nombres séparés par ';' (virgule décimale permise) ou par ',' / espaces."""
    t = text.strip()
    parts = [p.strip().replace(",", ".") for p in t.split(";")] if ";" in t else t.replace(",", " ").split()
    try:
        values = [float(Fraction(p)) for p in parts if p]
    except (ValueError, ZeroDivisionError):
        raise ValueError("Nombres séparés par des ; (ex. 12 ; 15,5 ; 9) ou par des virgules (ex. 12, 15.5, 9)") from None
    if len(values) < 2:
        raise ValueError("Il faut au moins 2 valeurs")
    return values


################### mise en forme des nombres ###################

def fmt(v, digits=4):
    """Valeur décimale arrondie : 3.0 -> '3', 1.41421356 -> '1.4142'."""
    if isinstance(v, Fraction) and v.denominator == 1 and abs(v.numerator) < 10**12:
        return str(v.numerator)
    try:
        f = float(v)
    except OverflowError:
        return "(nombre trop grand)"
    if abs(f) >= 1e12:
        return f"{f:.6e}"
    r = round(f, digits)
    if r == 0:
        return "0"
    if r.is_integer():
        return str(int(r))
    return f"{r:.{digits}f}".rstrip("0").rstrip(".")

def fmt_q(v):
    """Valeur exacte si c'est une fraction « raisonnable » (2/3), sinon décimale."""
    if isinstance(v, Fraction) and v.denominator <= 1000 and abs(v.numerator) < 10**12:
        return str(v)
    return fmt(v)


def fmt_point(x, y):
    return f"({fmt_q(x)} ; {fmt_q(y)})"

def paren(v):
    """Met entre parenthèses les nombres négatifs ou fractionnaires (pour écrire un calcul)."""
    s = fmt_q(v)
    return f"({s})" if v < 0 or "/" in s else s

def simplify_sqrt(d):
    """√d = k·√r avec r entier sans facteur carré. Renvoie (k, r), ou None si d < 0 ou trop grand."""
    d = to_fraction(d)
    if d < 0:
        return None
    if d == 0:
        return Fraction(0), 1
    n = d.numerator * d.denominator          # √(p/q) = √(p·q)/q
    if n > 10**12:
        return None
    k, f = 1, 2
    while f * f <= n:
        while n % (f * f) == 0:
            n //= f * f
            k *= f
        f += 1
    return Fraction(k, d.denominator), n

def fmt_surd(m, s, r, sign=1):
    """Écrit m + sign·s·√r (m, s rationnels, s > 0) sous la forme (A ± B√r)/D."""
    m, s = Fraction(m), Fraction(s)
    D = math.lcm(m.denominator, s.denominator)
    A, B = int(m * D), int(s * D)
    root = f"{'' if B == 1 else B}√{r}"
    if A == 0:
        num = ("-" if sign < 0 else "") + root
        return num if D == 1 else f"{num}/{D}"
    num = f"{A} {'+' if sign > 0 else '-'} {root}"
    return num if D == 1 else f"({num})/{D}"

def fmt_sqrt(d2):
    """√d2 sous forme exacte simplifiée + valeur approchée : √20 -> '2√5 ≈ 4.4721'."""
    d2 = to_fraction(d2)
    simplified = simplify_sqrt(d2)
    value = math.sqrt(d2)
    if simplified is None:
        return fmt(value)
    k, r = simplified
    if r == 1:
        return fmt_q(k)
    return f"{fmt_surd(0, k, r)} ≈ {fmt(value)}"

def format_terms(terms):
    """[(coef, 'x²'), (coef, 'x'), (coef, '')] -> '3x² - x + 1/2' (coefficients nuls omis)."""
    parts = []
    for coef, monomial in terms:
        if coef == 0:
            continue
        magnitude = abs(coef)
        if not monomial:
            body = fmt_q(magnitude)
        elif magnitude == 1:
            body = monomial
        else:
            s = fmt_q(magnitude)
            body = (f"({s})" if "/" in s else s) + monomial
        parts.append(("-" if coef < 0 else "+", body))
    if not parts:
        return "0"
    text = ("-" if parts[0][0] == "-" else "") + parts[0][1]
    for sign, body in parts[1:]:
        text += f" {sign} {body}"
    return text

SUPERSCRIPTS = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")

def interval_table(points, rows):
    """Tableau de signes / de variations.
    points : libellés des valeurs remarquables de x (dans l'ordre croissant).
    rows : liste de (intitulé, cellules des intervalles [len(points)+1], cellules aux points [len(points)],
           extrémité gauche, extrémité droite)."""
    header = ["x", "-∞"]
    for p in points:
        header += ["", p]
    header += ["", "+∞"]
    table = [header]
    for name, intervals, at_points, left, right in rows:
        row = [name, left]
        for i in range(len(points)):
            row += [intervals[i], at_points[i]]
        row += [intervals[-1], right]
        table.append(row)
    return Table(table)

def signs_between(f, xs):
    """Signe ('+' ou '-') de f sur chaque intervalle délimité par les valeurs triées xs."""
    if not xs:
        tests = [0.0]
    else:
        tests = [xs[0] - 1] + [(a + b) / 2 for a, b in zip(xs, xs[1:])] + [xs[-1] + 1]
    return ["+" if f(t) > 0 else "-" for t in tests]


################### tracé (matplotlib) ###################

def start_graph():
    plt.xlabel('X')
    plt.ylabel('Y')
    plt.axhline(y=0, color='black', linewidth=1)
    plt.axvline(x=0, color='black', linewidth=1)

def finish_graph(view=None, equal=True):
    """Légende + grille (l'affichage se fait ensuite : plt.show() en console, image PNG en web).
    view = (xmin, xmax, ymin, ymax) pour fixer la zone visible ; equal = repère orthonormé."""
    if view:
        plt.xlim(view[0], view[1])
        plt.ylim(view[2], view[3])
        if equal:
            plt.gca().set_aspect('equal', adjustable='box')
    elif equal:
        plt.axis('equal')
    if plt.gca().get_legend_handles_labels()[0]:
        plt.legend()
    plt.grid(True)

def mark(x, y, text=None, color='black', label=None):
    """Point mis en évidence, avec une étiquette éventuelle à côté."""
    plt.scatter([float(x)], [float(y)], color=color, s=40, zorder=5, label=label)
    if text:
        plt.annotate(text, (float(x), float(y)), textcoords="offset points", xytext=(6, 6), fontsize=9)


def has_graph():
    return bool(plt.gcf().axes)
