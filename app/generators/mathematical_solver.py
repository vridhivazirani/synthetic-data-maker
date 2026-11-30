"""Mathematical Constraint Solver: Safely evaluates coupled physical laws and formulas."""
from __future__ import annotations

import math
import re
from typing import Any, Dict


class MathematicalSolver:
    """Evaluates mathematical relations to ensure cross-column physical and business coherence."""

    SAFE_ENV = {
        "abs": abs,
        "round": round,
        "min": min,
        "max": max,
        "sqrt": math.sqrt,
        "pow": math.pow,
        "sin": math.sin,
        "cos": math.cos,
        "exp": math.exp,
        "log": math.log,
        "pi": math.pi,
    }

    @classmethod
    def evaluate_formula(cls, formula: str, context: Dict[str, Any]) -> Any:
        """Safely evaluate mathematical formula string given row context."""
        safe_dict = dict(cls.SAFE_ENV)
        safe_dict.update(context)

        # Replace ^ with ** for power
        sanitized = formula.replace("^", "**")

        try:
            val = eval(sanitized, {"__builtins__": {}}, safe_dict)
            if isinstance(val, float):
                return round(val, 4)
            return val
        except Exception:
            return None

    @classmethod
    def check_constraint(cls, formula: str, context: Dict[str, Any]) -> bool:
        """Evaluate a boolean constraint expression."""
        safe_dict = dict(cls.SAFE_ENV)
        safe_dict.update(context)
        sanitized = formula.replace("^", "**")

        try:
            return bool(eval(sanitized, {"__builtins__": {}}, safe_dict))
        except Exception:
            return False

