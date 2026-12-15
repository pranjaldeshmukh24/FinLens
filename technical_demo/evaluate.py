"""Run a tiny synthetic diagnostic suite; never score real financial claims."""
import json
from .engine import calculate

CASES = (
    ("revenue_comparison", "side_by_side", None, ("12000", "9000")),
    ("revenue_comparison", "absolute_difference", "3000", ("12000", "9000")),
    ("alpha_growth", "reported_yoy_growth", "20.00", ("10000", "12000")),
    ("revenue_comparison", "reported_yoy_growth", "blocked", ()),
    ("alpha_growth", "absolute_difference", "blocked", ()),
    ("unknown_pair", "side_by_side", "blocked", ()),
    ("revenue_comparison", "investment_advice", "blocked", ()),
)


def run():
    checks = []
    for i, (pair, op, expected, amounts) in enumerate(CASES, 1):
        try:
            r = calculate(pair, op)
            passed = (expected != "blocked" and r["value"] == expected
                      and tuple(o["value"] for o in r["operands"]) == amounts
                      and all(o["source"].startswith("SYNTHETIC-") for o in r["operands"]))
        except ValueError:
            passed = expected == "blocked"
        checks.append({"case": i, "operation": op, "expected_block": expected == "blocked", "passed": passed})
    return {"synthetic_diagnostic_only": True, "cases": len(checks),
            "passed": sum(c["passed"] for c in checks), "checks": checks}


if __name__ == "__main__":
    result = run()
    print(json.dumps(result, indent=2))
    raise SystemExit(result["passed"] != result["cases"])
