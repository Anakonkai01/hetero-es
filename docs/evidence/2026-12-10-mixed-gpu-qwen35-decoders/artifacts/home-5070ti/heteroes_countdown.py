"""HeteroES Countdown scorer (runtime/src/heteroes/v3/scoring.py `_countdown`, copied verbatim in behaviour):
1.0 for an equation in the last <answer> tag that uses every given number once and equals the target, 0.1 for any
other answer, 0.0 without an answer. The expression is parsed, never evaluated."""

import ast
from fractions import Fraction
import operator
import re

_ANSWER_TAG = re.compile(r"<answer>(.*?)</answer>", re.DOTALL)
_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


def _value(node, used):
    if isinstance(node, ast.Constant) and type(node.value) is int:
        used.append(node.value)
        return Fraction(node.value)
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        left, right = _value(node.left, used), _value(node.right, used)
        if left is None or right is None or (isinstance(node.op, ast.Div) and right == 0):
            return None
        return _OPS[type(node.op)](left, right)
    return None


def score(text, row):
    numbers = sorted(int(n) for n in re.split(r"[\s,\[\]]+", str(row["nums"]).strip()) if n)
    target = Fraction(int(row["target"]))
    found = _ANSWER_TAG.findall(text)
    if not found:
        return 0.0
    try:
        tree = ast.parse(found[-1].strip(), mode="eval")
    except (SyntaxError, ValueError):
        return 0.1
    used = []
    value = _value(tree.body, used)
    return 1.0 if value is not None and sorted(used) == numbers and value == target else 0.1
