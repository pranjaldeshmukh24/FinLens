# EXP-024C — HUL core source review

**Objective:** Validate 36 selected current-quarter consolidated values against the original 12 Excel workbooks. Use the existing blinded queue and freeze source readings before accessing extracted candidate values.

**Method:** Check exact source SHA-256, original sheet and cell coordinates, label, statement title, currency unit, current-quarter column and date, plus explicit continuing-operation headings. Require literal numeric cells. Preserve source values and scopes; compare exact decimals only after reference freeze. No rounding or automatic approvals.

**Development results:** 36/36 source readings, 12/12 source workbooks, all selected cells literal numeric, all explicit INR crore headers. 20 observations have unspecified as-reported scope, four explicitly continuing operations, 12 total profit as reported. One selected group has an existing precision-artifact flag; it is retained. Eight new tests passed. Full local candidate comparison pending.

**Limitations:** Same-source reread using workbook library and reviewed header configuration, not independent human validation or a held-out extraction benchmark. Source document scope, conflicting comparative values and final approval still require review. No new facts approved or cloud ingestion allowed. Keep frozen references and outputs private.
