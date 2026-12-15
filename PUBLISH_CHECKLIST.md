# Publication checklist

1. Extract this folder separately from the real FinLens project. Inspect README, prototype, synthetic code and evaluation summary.
2. Run `python3 -m unittest discover -s tests -v` and `python3 -m technical_demo.evaluate`.
3. Create an empty private GitHub repository named `finlens` (no auto-generated README). From this folder only, run:

```bash
git init
git add README.md .gitignore PUBLISH_CHECKLIST.md docs/evaluation-summary.md prototype/index.html technical_demo/__init__.py technical_demo/engine.py technical_demo/evaluate.py tests/test_demo.py
git diff --cached --stat
git diff --cached
git commit -m "Add FinLens portfolio prototype and synthetic technical demo"
git branch -M main
```

4. Copy the HTTPS repository URL from GitHub and run `git remote add origin YOUR_REPOSITORY_URL`, replacing the placeholder with your actual URL. Run `git push -u origin main`. Authenticate via GitHub if prompted.
5. Review the repository files in GitHub before changing visibility to public. Do not publish raw filings, real financial records, private logs, source authorization, credentials, or the private documentation archive.
6. Deploy only `prototype/` to a static website host if desired. The prototype needs no AI or backend.

This package is not the full runnable MVP. Do not copy its files over the private local project. No external publication has been performed. A .gitignore cannot remove already tracked files or secrets from Git history.
