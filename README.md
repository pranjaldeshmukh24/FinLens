# FinLens

**Building a financial research assistant that knows when not to answer.**

FinLens is an AI-assisted product portfolio project: a bounded local financial research MVP with evidence-grounded answers, deterministic calculations and an evaluation harness. This portfolio repository contains the **interactive design prototype**, an aggregate evaluation summary and a runnable synthetic technical example. It does not contain the private working application or financial corpus.

## Explore the prototype

Open [prototype/index.html](prototype/index.html) locally in your browser. Try a financial lookup, compare two fictional companies, explore a calculation, expand example citations, or ask a follow-up. Arbitrary questions show a placeholder response. No AI, API, database or live financial data is connected. All example values and citations are fictional.

## Run the synthetic technical example

From the repository root, using Python 3.10 or later (standard library only):

```bash
python3 -m unittest discover -s tests -v
python3 -m technical_demo.evaluate
```

The small example adapts the local calculation engine’s bounded-pair, Decimal arithmetic, operand validation and citation design using entirely fictional companies and source identifiers. It is not the original financial pipeline, its actual permission system, RAG, shadow service or historical test suite. Its 12 unit tests and seven synthetic diagnostic cases are separate from the 664 local MVP regression tests.

## Product decisions

- Free-text conversational research instead of a mandatory company dropdown, redesigned after owner UAT.
- Structured financial retrieval for reported metrics, semantic retrieval for narrative evidence, and source-grounded answers.
- Python-based arithmetic on explicitly authorized pairs; no unrestricted calculations or investment advice.
- Offline and local shadow evaluation, preserving unsuccessful experiments rather than promoting unvalidated models.

## Results

| Measure | Observed result |
|---|---:|
| Software regression suite (dashboard milestone) | 664/664 |
| Final serving challenge (AI-authored, code-aware) | 22/25 (88%) |
| Answerable cases | 8/11 |
| Non-answer cases | 14/14 |
| Authorized arithmetic diagnostic checks | 10/10 |

See [evaluation summary](docs/evaluation-summary.md) for limitations and historical results. These are local owner-reported or programmed checks, not independent gold labels, production traffic or commercial impact.

## Architecture of the local MVP (not included here)

```mermaid
flowchart TD
    Q[Free-text question] --> P[Bounded planner and policy checks]
    P --> F[Structured financial lookup]
    P --> N[Semantic narrative retrieval]
    P --> A[Authorized pair arithmetic]
    F --> E[Evidence and permission checks]
    N --> E
    A --> E
    E --> R[Grounded response or abstention]
    R --> V[Local evaluation logs]
```

## Release status

Bounded owner-only local demo; public live financial service not authorized. The scripted prototype can be shared separately after owner review. Independent user research, broader validated query coverage, expanded evidence permissions, authentication, secure storage and monitoring remain future work. No investment advice.

The full local application source and private evidence are not in this repository. Do not imply that this repository reproduces the financial MVP. Full source publication requires a separate review of the actual checkout, fixtures, and applicable model/data/dependency licenses.
