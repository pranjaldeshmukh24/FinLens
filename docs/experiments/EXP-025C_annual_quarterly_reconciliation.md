# EXP-025C — Annual and quarterly reconciliation

## Objective and design
Compare 45 annual income targets (three per company-year) with four original quarterly observations, only where the metric identity agrees. Preserve source IDs, units, scope and reporting versions. Use Decimal. No approval or user-facing calculation is permitted. For Maruti FY24, separately substitute the six already reviewed comparative observations without overwriting original figures. Do not equate HUL product sales with annual revenue from operations. Do not sum stock balances or treat annual cash flows as quarterly values.

## Development results
Inputs: actual uploaded quarterly register (180), Maruti comparative register (6), annual version review (70); annual current and comparative registers (105 each) reconstructed from the previously frozen annual reading register. All 70 reconstructed version rows match the actual upload. All 70 uploaded deltas independently recalculated correctly. 45 targets: 36 original numerical agreements; three metric-definition mismatches (HUL); one reporting-scope mismatch (HUL FY26 total income); five unresolved numerical differences (Maruti). Six annual version conflicts are retained separately. No permission granted.

Maruti FY24 annual minus original quarterly sum / annual minus version-adjusted quarterly sum, INR crore:
- Revenue: 462.9 / 0.1.
- Total income: 568.7 / -27.4.
- Period profit: 39.6 / 0.2.
The small residuals may reflect reported precision; not confirmed. FY25 and FY26 total income residuals: -130.4 and -16.2. Do not assume restatement or rounding causes without evidence.

## Limitations
Nine isolated tests passed. Real-data pure reconciliation executed successfully; full Mac filesystem integration, including rehashing 75 original source files, awaits execution. Annual observation inputs reconstructed, not uploaded directly; canonical JSON digests enforce equality. Numerical agreement is not independent validation or proof of comparability. Eight Reliance quarterly aliases remain provisional. HDFC merger and accounting changes remain flagged. No cloud ingestion or release approval.
