"""The three tools, their descriptions, and the function that runs them."""
import ast
import json
import operator
from datetime import datetime
from pathlib import Path

# Only these operators are allowed in the calculator (no eval).
OPERATORS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod, ast.Pow: operator.pow,
    ast.USub: operator.neg, ast.UAdd: operator.pos,
}


def _evaluate(node):
    """Walk the syntax tree and compute numbers and allowed operators only."""
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
        left, right = _evaluate(node.left), _evaluate(node.right)
        if isinstance(node.op, ast.Pow) and (abs(left) > 1000 or abs(right) > 100):
            raise ValueError("Power is too large")
        return OPERATORS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in OPERATORS:
        return OPERATORS[type(node.op)](_evaluate(node.operand))
    raise ValueError("Unsupported expression")


def calculator(expression):
    return {"result": _evaluate(ast.parse(expression, mode="eval").body)}


def lookup_product(name):
    path = Path(__file__).parent / "products.json"
    products = json.loads(path.read_text(encoding="utf-8"))
    matches = {k: v for k, v in products.items() if name.strip().lower() in k}
    if matches:
        return matches
    return {"error": "Product not found", "available": list(products)}


def current_datetime():
    return {"now": datetime.now().strftime("%A, %Y-%m-%d %H:%M:%S")}


def _schema(name, description, parameters):
    """Build a tool definition: name, description and parameters."""
    return {"type": "function", "function": {
        "name": name,
        "description": description,
        "parameters": {
            "type": "object",
            "properties": {k: {"type": "string", "description": v} for k, v in parameters.items()},
            "required": list(parameters),
        },
    }}


TOOLS = [
    _schema("calculator", "Evaluate an arithmetic expression.",
            {"expression": "For example: (25 * 4) + 10"}),
    _schema("lookup_product", "Get the price and stock of a product in the store.",
            {"name": "Product name in English, for example: laptop"}),
    _schema("current_datetime", "Get the current local date and time.", {}),
]

FUNCTIONS = {
    "calculator": calculator,
    "lookup_product": lookup_product,
    "current_datetime": current_datetime,
}


def run_tool(name, arguments):
    """Run one tool call. Errors go back to the model as text."""
    try:
        return json.dumps(FUNCTIONS[name](**json.loads(arguments or "{}")))
    except Exception as error:
        return json.dumps({"error": str(error)})
