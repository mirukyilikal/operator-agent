# Verified Delivery Operator

A persistent, multi-agent operator agent that runs sales for the
products its owner registers. First product: the Week 2 Verified
Delivery Harness (P001). Second product: Backlog Triage Assessment
(P002, draft — not for sale).

This is the Week 3 (TRP2) repository submission.

## What is here

| Path | What it is |
|---|---|
| `README.md` | This file — start here |
| `ARCHITECTURE.md` | Agents, roles, tools, work flow, persistence, policy tiers, registry entry points (≤2 pages) |
| `CONTEXT.md` | Per-agent context recipes, shared-fact sources, memory scoping, compaction |
| `OFFER.md` | Products, capability claims → evidence files, limitations, pricing |
| `RULES.md` | 14 owner rules (OR-01…OR-14), each with owner and scope |
| `AUTONOMY.md` | Which actions run alone, which wait for the owner, which never run — backed by traces |
| `CLAIMS.md` | Claims about the system, each with the file that backs it, known gaps, note to owner |
| `FAILURES.md` | Each interim scenario, the eval built from it, before/after results |
| `RESULTS.md` | Goal measure, messages, claims→evidence, opt-outs, repeats, pilots, cost |
| `model_gateway.py` | Three-model gateway (Gemini / Groq / OpenRouter) with cost tracking and fallback |
| `market/` | The 33-team simulated market (roster + profiles) |
| `registries/` | Owner, product and agent registry entries (YAML) |
| `memory/` | Memory snapshots per simulated week |
| `traces/` | Traces of the submitted sales week |
| `evals/` | Eval cases and version results (pass^k) |

## How to start it

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then fill in the three API keys