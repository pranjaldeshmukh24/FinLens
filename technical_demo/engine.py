"""Standalone synthetic adaptation of the FinLens bounded-pair arithmetic design.

No original financial evidence, permission files, RAG models or live financial data.
The static allowlist below is a fictional demo configuration, not an actual authorization.
"""
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP, localcontext


@dataclass(frozen=True)
class Record:
    record_id: str
    company: str
    metric: str
    period_end: str
    duration_months: int
    basis: str
    unit: str
    value: str
    source: str


RECORDS = {
    "A24": Record("A24", "Demo Alpha", "revenue_from_operations", "2024-03-31", 12, "consolidated", "INR crore", "10000", "SYNTHETIC-A24"),
    "A25": Record("A25", "Demo Alpha", "revenue_from_operations", "2025-03-31", 12, "consolidated", "INR crore", "12000", "SYNTHETIC-A25"),
    "B25": Record("B25", "Demo Beta", "revenue_from_operations", "2025-03-31", 12, "consolidated", "INR crore", "9000", "SYNTHETIC-B25"),
}
PAIRS = {
    "revenue_comparison": ("A25", "B25", ("side_by_side", "absolute_difference")),
    "alpha_growth": ("A24", "A25", ("reported_yoy_growth",)),
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def validate(left, right, operation):
    require(left.metric == right.metric and left.basis == right.basis == "consolidated"
            and left.unit == right.unit == "INR crore"
            and left.duration_months == right.duration_months == 12, "Incompatible operands")
    if operation == "reported_yoy_growth":
        require(left.company == right.company and left.period_end == "2024-03-31"
                and right.period_end == "2025-03-31", "Incompatible growth periods")
    else:
        require(left.company != right.company and left.period_end == right.period_end,
                "Incompatible comparison companies or dates")
    x, y = Decimal(left.value), Decimal(right.value)
    require(x.is_finite() and y.is_finite() and x >= 0 and y >= 0, "Invalid amounts")
    return x, y


def calculate(pair, operation):
    """Use only explicitly enumerated fictional pairs and operations."""
    require(pair in PAIRS, "Unsupported pair")
    lkey, rkey, allowed = PAIRS[pair]
    require(operation in allowed, "Unsupported operation")
    left, right = RECORDS[lkey], RECORDS[rkey]
    with localcontext() as ctx:
        ctx.prec = 50
        x, y = validate(left, right, operation)
        value, formula, unit = None, None, left.unit
        if operation == "absolute_difference":
            value, formula = format(abs(y - x), "f"), "abs(right - left)"
        elif operation == "reported_yoy_growth":
            require(x > 0, "Growth undefined for nonpositive base")
            value = format(((y - x) / x * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), "f")
            formula, unit = "(current - prior) / prior * 100", "percent"
    return {"status": "simulated_result", "pair": pair, "operation": operation,
            "value": value, "unit": unit, "formula": formula,
            "operands": [{"company": r.company, "period_end": r.period_end,
                          "metric": r.metric, "basis": r.basis, "unit": r.unit,
                          "value": r.value, "source": r.source} for r in (left, right)],
            "synthetic_only": True, "model_calls": 0, "production_validated": False}
