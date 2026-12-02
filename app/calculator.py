"""Motor de cálculo seguro para la calculadora científica.

Evalúa expresiones matemáticas recorriendo el AST de Python y permitiendo
solo números, operadores aritméticos, constantes y funciones de una lista
blanca. Nunca usa eval(), así que no se puede ejecutar código arbitrario.
"""

from __future__ import annotations

import ast
import math
import operator
from typing import Callable

MAX_EXPRESSION_LENGTH = 500
MAX_EXPONENT = 10_000
MAX_FACTORIAL = 170


class CalculationError(ValueError):
    """Error de sintaxis o de dominio al evaluar una expresión."""


def _factorial(x: float) -> float:
    if x < 0 or x != int(x):
        raise CalculationError("El factorial solo admite enteros no negativos")
    if x > MAX_FACTORIAL:
        raise CalculationError(f"Factorial demasiado grande (máx. {MAX_FACTORIAL})")
    return float(math.factorial(int(x)))


def _log_base(x: float, base: float = 10) -> float:
    return math.log(x, base)


def _nroot(x: float, n: float) -> float:
    if n == 0:
        raise CalculationError("El índice de la raíz no puede ser 0")
    if x < 0 and int(n) == n and int(n) % 2 == 1:
        return -((-x) ** (1 / n))
    return x ** (1 / n)


def _build_functions(angle_mode: str) -> dict[str, Callable[..., float]]:
    deg = angle_mode == "deg"
    to_rad = math.radians if deg else (lambda v: v)
    from_rad = math.degrees if deg else (lambda v: v)

    return {
        # Trigonométricas
        "sin": lambda x: math.sin(to_rad(x)),
        "cos": lambda x: math.cos(to_rad(x)),
        "tan": lambda x: math.tan(to_rad(x)),
        "asin": lambda x: from_rad(math.asin(x)),
        "acos": lambda x: from_rad(math.acos(x)),
        "atan": lambda x: from_rad(math.atan(x)),
        # Hiperbólicas
        "sinh": math.sinh,
        "cosh": math.cosh,
        "tanh": math.tanh,
        # Logaritmos y exponenciales
        "ln": math.log,
        "log": _log_base,
        "log2": math.log2,
        "exp": math.exp,
        # Raíces y potencias
        "sqrt": math.sqrt,
        "cbrt": lambda x: math.copysign(abs(x) ** (1 / 3), x),
        "root": _nroot,
        "pow": math.pow,
        # Otras
        "abs": abs,
        "fact": _factorial,
        "floor": math.floor,
        "ceil": math.ceil,
        "round": round,
    }


CONSTANTS: dict[str, float] = {
    "pi": math.pi,
    "e": math.e,
    "tau": math.tau,
}

FUNCTION_DOCS: dict[str, str] = {
    "sin(x)": "Seno",
    "cos(x)": "Coseno",
    "tan(x)": "Tangente",
    "asin(x)": "Arcoseno",
    "acos(x)": "Arcocoseno",
    "atan(x)": "Arcotangente",
    "sinh(x)": "Seno hiperbólico",
    "cosh(x)": "Coseno hiperbólico",
    "tanh(x)": "Tangente hiperbólica",
    "ln(x)": "Logaritmo natural",
    "log(x[, base])": "Logaritmo (base 10 por defecto)",
    "log2(x)": "Logaritmo base 2",
    "exp(x)": "e elevado a x",
    "sqrt(x)": "Raíz cuadrada",
    "cbrt(x)": "Raíz cúbica",
    "root(x, n)": "Raíz n-ésima",
    "pow(x, y)": "x elevado a y",
    "abs(x)": "Valor absoluto",
    "fact(x)": "Factorial (también x!)",
    "floor(x)": "Redondeo hacia abajo",
    "ceil(x)": "Redondeo hacia arriba",
    "round(x[, n])": "Redondeo a n decimales",
}

_BIN_OPS: dict[type, Callable[[float, float], float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.FloorDiv: operator.floordiv,
}

_UNARY_OPS: dict[type, Callable[[float], float]] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def _normalize(expression: str) -> str:
    """Convierte la notación de la calculadora a sintaxis de Python."""
    expr = (
        expression.replace("×", "*")
        .replace("÷", "/")
        .replace("−", "-")
        .replace("π", "pi")
        .replace("√", "sqrt")
        .replace("^", "**")
    )
    # Factorial postfijo: 5! -> fact(5), (2+3)! -> fact((2+3))
    while "!" in expr:
        idx = expr.index("!")
        if idx == 0:
            raise CalculationError("'!' debe ir después de un número")
        end = idx
        start = idx - 1
        if expr[start] == ")":
            depth = 0
            while start >= 0:
                if expr[start] == ")":
                    depth += 1
                elif expr[start] == "(":
                    depth -= 1
                    if depth == 0:
                        break
                start -= 1
            if start < 0:
                raise CalculationError("Paréntesis desbalanceados")
        else:
            while start >= 0 and (expr[start].isalnum() or expr[start] in "._"):
                start -= 1
            start += 1
        operand = expr[start:end]
        if not operand:
            raise CalculationError("'!' debe ir después de un número")
        expr = f"{expr[:start]}fact({operand}){expr[idx + 1:]}"
    return expr


class _Evaluator:
    def __init__(self, angle_mode: str, ans: float):
        self.functions = _build_functions(angle_mode)
        self.names = {**CONSTANTS, "ans": ans}

    def visit(self, node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return self.visit(node.body)

        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
                raise CalculationError("Solo se permiten números")
            return node.value

        if isinstance(node, ast.Name):
            if node.id in self.names:
                return self.names[node.id]
            raise CalculationError(f"Nombre desconocido: '{node.id}'")

        if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
            return _UNARY_OPS[type(node.op)](self.visit(node.operand))

        if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
            left = self.visit(node.left)
            right = self.visit(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > MAX_EXPONENT:
                raise CalculationError("Exponente demasiado grande")
            return _BIN_OPS[type(node.op)](left, right)

        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.keywords:
                raise CalculationError("Llamada a función no permitida")
            name = node.func.id
            if name not in self.functions:
                raise CalculationError(f"Función desconocida: '{name}'")
            args = [self.visit(arg) for arg in node.args]
            try:
                return self.functions[name](*args)
            except TypeError as exc:
                raise CalculationError(f"Argumentos inválidos para '{name}'") from exc

        raise CalculationError("Expresión no soportada")


def evaluate(expression: str, angle_mode: str = "rad", ans: float = 0.0) -> float:
    """Evalúa una expresión y devuelve el resultado numérico."""
    if angle_mode not in ("rad", "deg"):
        raise CalculationError("angle_mode debe ser 'rad' o 'deg'")
    if not expression or not expression.strip():
        raise CalculationError("La expresión está vacía")
    if len(expression) > MAX_EXPRESSION_LENGTH:
        raise CalculationError("La expresión es demasiado larga")

    source = _normalize(expression.strip())
    try:
        tree = ast.parse(source, mode="eval")
    except SyntaxError as exc:
        raise CalculationError("Error de sintaxis") from exc

    try:
        result = _Evaluator(angle_mode, ans).visit(tree)
    except ZeroDivisionError as exc:
        raise CalculationError("División entre cero") from exc
    except OverflowError as exc:
        raise CalculationError("Resultado demasiado grande") from exc
    except ValueError as exc:
        if isinstance(exc, CalculationError):
            raise
        raise CalculationError("Error de dominio matemático") from exc

    if isinstance(result, complex):
        raise CalculationError("El resultado es un número complejo")
    result = float(result)
    if math.isnan(result) or math.isinf(result):
        raise CalculationError("Resultado no definido")

    # Limpia ruido de coma flotante (p. ej. sin(180°) = 1.2e-16 -> 0)
    rounded = round(result, 12)
    return 0.0 if rounded == 0 else rounded
