# Replaying the historical judge experiment

The original Step 37B experiment is preserved unchanged. Its input snapshot contains 50 original questions/responses and labels. The replay uses the original evaluator and its fixed prompt, the same approved corpus, pinned Qwen model and exact runtime metadata. It does not reconstruct the original SQLite session database. The historical session JSON exports are for inspection, not byte-identical database replacements.

From the repository root, after completing the README environment, source corpus and model setup:

```bash
# Public model weights only, if not already cached:
python src/answer_local_query.py --local-use-confirmed download-model
# Integrity-only check; no inference:
python scripts/replay_frozen_judge.py --local-use-confirmed --verify-only
# Replay all 50 inputs:
python scripts/replay_frozen_judge.py --local-use-confirmed
```

The original judge code, prompt, canonical input/result/metadata hashes, summary, approved evidence and retrieval lineage must match. Inference is offline, CPU float32, with the original deterministic decoding settings. The runtime package versions must match the frozen metadata. The Python network audit hook is not an operating-system sandbox.

The script compares all non-latency result fields, including raw text, separately from model/combined verdict and structural checks. Exit 0 means the selected integrity/replay checks match; exit 2 means replay differences; other nonzero exits indicate execution or integrity problems. Differences are retained and reported, not tuned away. New results and comparison are saved to a separate local temporary directory, not committed. Runtime latency is recorded but not expected to match. Deterministic decoding alone does not guarantee bit-identical behavior on another machine.

A successful replay reproduces the original experiment's behavior, **not** a validated judge. Original reserved proxy agreement: 35/40; all 5 reference failures accepted. Original reviewed smoke agreement: 6/8; both failures accepted. Owner session agreement: 2/2; no labeled negatives. Groups may overlap; labels are proxy/owner, not independent gold. The reader candidate and judge remain unapproved for serving or automated acceptance.

The original `README_STEP37B.md` documents the local-only controls at the time of the first experiment. The reviewed frozen input/result files and aliased JSON exports were subsequently approved by the owner for portfolio publication. Original session databases remain excluded. Replay is separate from reconstructing those databases or the original aggregate dashboard's live database queries.
