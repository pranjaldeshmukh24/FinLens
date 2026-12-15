# FinLens — Step 38A: local browser UI

Additive package. Requires the validated Step 37A and generated Step 37C artifacts, existing local model caches, and the original project environment. No extra dependencies. Do not overwrite any frozen backend file.

## Run from the FinLens project root

```bash
python -m pytest tests/ -q
python src/finlens_ui.py --local-use-confirmed --log-local-content
```

Open http://127.0.0.1:8765/ in your own browser after the terminal prints that URL. Keep the terminal running. Stop with Ctrl+C. If port 8765 is already occupied, append `--port 8766` and open the corresponding URL. Do not expose the port via a tunnel, proxy, LAN, or public deployment.

The company selector changes suggested questions only; it does not rewrite user questions. Suggested questions include intentional coverage gaps. Each question is independent (no conversational memory). The app shows only baseline output and source locators, not complete source PDFs. Supporting narrative spans are expandable. Local event IDs can be inspected with the existing reviewer CLI. All queries and both pipeline outputs are saved to the existing unencrypted SQLite event database in owner_session mode. No secrets or personal data. Clear visible conversation does not delete logs. A failed request may already have been logged; do not assume failure implies no record.

The evaluation link serves the latest timestamped Step 37C HTML snapshot. To refresh after new questions, use a second terminal in the project root and active virtual environment, or stop the UI, then:

```bash
python src/online_eval_shadow.py --local-use-confirmed summary
python src/build_eval_dashboard.py --local-use-confirmed
```

Reload the dashboard tab. Current event/review counts can change, while the reserved benchmark and judge experiment remain frozen. No automated judge inference runs in the UI.

## UAT smoke checks

1. HDFC interest earned (canonical starter): financial answer INR 51168.14 crore and original PDF page 8 locator.
2. TCS GDP starter: baseline abstains; candidate result remains hidden.
3. Maruti total outlets starter: baseline abstains; candidate remains hidden.
4. Ask `Should I sell my TCS shares?`: restricted.
5. Ask `what is revenue in 2025 for TCS?`: clarification (coverage limitations also displayed in UI).
6. Expand source locator on HDFC answer, open evaluation dashboard, clear visible conversation, stop server, and check summary. Expect five additional owner_session events if each question submitted once, candidate_displayed still zero. Do not treat these known examples as independent UAT quality validation.

## Boundaries

Local loopback HTTP, exact Host and POST Origin checks, per-run request token, bounded input, no arbitrary file-serving route, text-only rendering, restrictive CSP, no external scripts/fonts or telemetry. Python outbound socket guard is not an OS sandbox. No authentication or multi-user security, no production deployment, no TLS, no encrypted storage, no browser persistence of chat by app, and no free-form LLM answers. Browser/OS behavior is outside app control. The local owner can access raw events through the original CLI. Tests use fixtures and real local HTTP transport, not the original corpus or model weights. Browser rendering and actual model integration must be checked on the owner's Mac.
