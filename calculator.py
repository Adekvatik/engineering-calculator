"""Вычисления инженерного калькулятора (без eval и без кода интерфейса)."""

import ast
import math
import operator

MAX_LENGTH = 200

OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: math.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}

CONSTANTS = {"pi": math.pi, "e": math.e}


def _factorial(x):
    if x < 0 or x != int(x) or x > 170:
        raise ValueError("Факториал: только целые числа от 0 до 170")
    return float(math.factorial(int(x)))


def _functions(degrees):
    to_rad = math.radians if degrees else float
    from_rad = math.degrees if degrees else float

    def tan(x):
        if abs(math.cos(to_rad(x))) < 1e-12:
            raise ValueError("Тангенс не определён")
        return math.tan(to_rad(x))

    return {
        "sin": lambda x: math.sin(to_rad(x)),
        "cos": lambda x: math.cos(to_rad(x)),
        "tan": tan,
        "asin": lambda x: from_rad(math.asin(x)),
        "acos": lambda x: from_rad(math.acos(x)),
        "atan": lambda x: from_rad(math.atan(x)),
        "ln": math.log,
        "log": math.log10,
        "sqrt": math.sqrt,
        "fact": _factorial,
    }


def calculate(expression, degrees=True):
    """Считает выражение. При любой ошибке вызывает ValueError с понятным текстом."""
    text = expression.strip()
    if not text:
        raise ValueError("Введите выражение")
    if len(text) > MAX_LENGTH:
        raise ValueError("Слишком длинное выражение")
    for old, new in (("×", "*"), ("÷", "/"), ("−", "-"), ("^", "**"), ("π", "pi"), ("√", "sqrt")):
        text = text.replace(old, new)

    functions = _functions(degrees)

    def walk(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return float(node.value)
        if isinstance(node, ast.Name) and node.id in CONSTANTS:
            return CONSTANTS[node.id]
        if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
            return OPERATORS[type(node.op)](walk(node.left), walk(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in OPERATORS:
            return OPERATORS[type(node.op)](walk(node.operand))
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in functions
            and len(node.args) == 1
            and not node.keywords
        ):
            return functions[node.func.id](walk(node.args[0]))
        raise ValueError("Ошибка в выражении")

    try:
        result = walk(ast.parse(text, mode="eval").body)
    except ZeroDivisionError:
        raise ValueError("Деление на ноль") from None
    except OverflowError:
        raise ValueError("Слишком большое число") from None
    except (SyntaxError, RecursionError):
        raise ValueError("Ошибка в выражении") from None
    except ValueError as error:
        if str(error).startswith(("math domain", "expected")):
            raise ValueError("Значение не определено") from None
        raise

    if not math.isfinite(result):
        raise ValueError("Слишком большое число")
    return 0.0 if abs(result) < 1e-12 else result
