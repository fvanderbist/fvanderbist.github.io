"""Polynômes à coefficients exacts (Fraction), stockés du degré 0 au degré n : [c, b, a] = ax² + bx + c."""
import math
import re
from dataclasses import dataclass
from fractions import Fraction

from .commun import SUPERSCRIPTS, fmt, fmt_q, fmt_surd, format_terms, simplify_sqrt


def trim(c):
    c = list(c)
    while len(c) > 1 and c[-1] == 0:
        c.pop()
    return c

_TERM = re.compile(r"([+-]?)(\d+(?:[./]\d+)?)?(\*?x(?:\^(\d+))?)?")

def parse_polynomial(text):
    """'2x² - 3x + 1', '-x^2 + 1/2', '(2/3)x - 4' -> [1, -3, 2]. Forme développée uniquement."""
    error = ValueError("Polynôme attendu sous forme développée (ex. 2x² - 3x + 1)")
    t = text.lower().replace(" ", "").replace(",", ".").replace("**", "^")
    t = t.replace("²", "^2").replace("³", "^3").replace("⁴", "^4")
    t = re.sub(r"^(f\(x\)|y)=", "", t)
    t = re.sub(r"\(([0-9./]+)\)", r"\1", t)          # (2/3)x -> 2/3x
    if not t or "(" in t or ")" in t:
        raise error
    coefficients = {}
    for term in re.findall(r"[+-]?[^+-]+", t):
        m = _TERM.fullmatch(term)
        if not m or not (m.group(2) or m.group(3)):
            raise error
        try:
            coef = Fraction(m.group(2)) if m.group(2) else Fraction(1)
        except ZeroDivisionError:
            raise error from None
        if m.group(1) == "-":
            coef = -coef
        power = (int(m.group(4)) if m.group(4) else 1) if m.group(3) else 0
        if power > 10:
            raise ValueError("Degré maximum : 10")
        coefficients[power] = coefficients.get(power, 0) + coef
    return trim([Fraction(coefficients.get(p, 0)) for p in range(max(coefficients) + 1)])

def parse_equation(text):
    """'2x² - 3x = -1' -> polynôme du membre de gauche moins celui de droite (= 0)."""
    if text.count("=") > 1:
        raise ValueError("Un seul signe = attendu")
    left, _, right = text.partition("=")
    a, b = parse_polynomial(left), parse_polynomial(right or "0")
    size = max(len(a), len(b))
    a, b = a + [0] * (size - len(a)), b + [0] * (size - len(b))
    return trim([Fraction(x - y) for x, y in zip(a, b)])

def degree(c):
    return len(trim(c)) - 1

def poly_format(c, var="x"):
    terms = []
    for p in range(len(c) - 1, -1, -1):
        monomial = "" if p == 0 else var if p == 1 else var + str(p).translate(SUPERSCRIPTS)
        terms.append((c[p], monomial))
    return format_terms(terms)

def poly_eval(c, x):
    result = 0
    for a in reversed(c):
        result = result * x + a
    return result


@dataclass
class Root:
    value: float
    label: str              # valeur exacte : '1/2', '(1 + √5)/2'
    exact: Fraction = None  # renseignée si la racine est rationnelle

    @property
    def display(self):
        return self.label if self.exact is not None else f"{self.label} ≈ {fmt(self.value)}"

def quadratic_roots(a, b, c):
    """Racines réelles de ax² + bx + c (a ≠ 0), sous forme exacte. Renvoie (Δ, [racines croissantes])."""
    delta = b * b - 4 * a * c
    if delta < 0:
        return delta, []
    if delta == 0:
        x = -b / (2 * a)
        return delta, [Root(float(x), fmt_q(x), x)]
    simplified = simplify_sqrt(delta)
    if simplified is None:                               # nombres trop grands : valeurs approchées
        roots = [(-b - s * math.sqrt(delta)) / (2 * a) for s in (1, -1)]
        return delta, sorted((Root(float(x), fmt(x)) for x in roots), key=lambda r: r.value)
    k, r = simplified                                    # √Δ = k√r
    if r == 1:
        roots = [Root(float(x), fmt_q(x), x) for x in ((-b - k) / (2 * a), (-b + k) / (2 * a))]
    else:
        m, s = -b / (2 * a), abs(k / (2 * a))            # x = m ± s√r
        roots = [Root(float(m) + sign * float(s) * math.sqrt(r), fmt_surd(m, s, r, sign)) for sign in (-1, 1)]
    return delta, sorted(roots, key=lambda root: root.value)

def coef_prefix(a):
    """Coefficient placé devant un produit : 1 -> '', -1 -> '-', 2/3 -> '(2/3)'."""
    if a == 1:
        return ""
    if a == -1:
        return "-"
    s = fmt_q(a)
    return f"({s})" if "/" in s else s

def linear_factor(root, power=1):
    """(x - 1/2), (x + 3), (x - (1 + √5)/2), x²..."""
    exponent = "" if power == 1 else str(power).translate(SUPERSCRIPTS)
    if root.exact is not None:
        if root.exact == 0:
            return "x" + exponent
        sign = "-" if root.exact > 0 else "+"
        return f"(x {sign} {fmt_q(abs(root.exact))}){exponent}"
    if root.label.startswith("-"):
        return f"(x + {root.label[1:]}){exponent}"
    return f"(x - {root.label}){exponent}"
