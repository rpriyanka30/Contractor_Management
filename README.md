# Contractor Compliance & Site-Access Agent

**Domain:** Oil, Gas & Mining · **Sub-process:** Contractor compliance · **Function:** Contractor management
**Problem statement:** Build a contractor compliance agent that verifies training, permits,
insurance, and toolbox records before site access. **Deliverable:** Access readiness checklist.

## Architecture

```
CSV data (contractors, training, permits, insurance, toolbox)
            │
            ▼
   rules.py  — deterministic rule engine (ground truth)
       - per-category pass/fail with reasons
       - weighted compliance score (0-100)
       - proactive "expiry radar" (flags renewals due soon,
         even for contractors who are currently cleared)
            │
   ┌────────┴─────────┐
   ▼                   ▼
app.py               agent.py
(Streamlit UI:        (agentic tool-calling layer:
 checklist table,      local LLM via Ollama calls rules.py
 per-contractor        functions as "tools", then explains
 detail view,          results in natural language — it can
 chat panel)           never override a compliance decision)
```

### Why this design (what to say if anyone asks about the AI)

This project deliberately separates **decision-making** from **reasoning**:

- **The rule engine (`rules.py`) is the single source of truth.** Whether a permit is
  expired or a coverage amount is too low is computed from real dates and status codes
  in the data — never guessed by a model. In a compliance system, an LLM that
  hallucinates "this permit looks fine" is a real liability, so it's not allowed to.
- **The agent (`agent.py`) is a genuine tool-calling LLM agent.** It receives the user's
  question, decides which of five tools to call (check a contractor, search by name,
  list everyone not cleared, list upcoming expiries, summarize a site), reads the tool's
  JSON result, and only then produces a natural-language answer. You can see every tool
  call it makes in the "🔧 Tool calls made by the agent" panel in the UI.
- **It's a hybrid architecture, not "LLM does everything" or "no AI at all."** That
  hybrid — deterministic core + agentic reasoning/orchestration layer on top — is the
  actual differentiator: it's both safer and more explainable than a pure end-to-end LLM
  approach, and more useful than a static rules-only dashboard because you can ask it
  open-ended questions.
- **It runs entirely locally via [Ollama](https://ollama.com), for $0.** No API key,
  no per-token cost, no data leaves your machine. This also means it works in a
  no-internet demo environment.
- **Extra feature beyond the base requirement:** the "expiry radar" proactively flags
  contractors who are compliant *today* but have a credential expiring within 14 days,
  so a compliance officer can act before someone gets turned away at the gate.

## Setup

### 1. Install Python dependencies
It's a good idea to do this inside a virtual environment so package versions don't
clash with other Python projects on your machine:
```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Install Ollama (free, local, one-time)
Download from **https://ollama.com** (Windows/Mac/Linux installers available).

On Windows and Mac, the installer sets Ollama up as a background service that starts
automatically — you generally do **not** need to run `ollama serve` yourself. Check it's
running with:
```bash
ollama list
```
If that returns without an error (even an empty list), Ollama is already up. Then pull a
tool-capable model, one-time (~4-5 GB):
```bash
ollama pull llama3.1
```
You can swap in any other tool-calling-capable Ollama model (e.g. `qwen2.5:7b-instruct`,
`mistral-nemo`) by changing `MODEL` at the top of `agent.py`.

> The dashboard (checklist + contractor detail tabs) works immediately even without
> Ollama running, since those use the rule engine directly. Only the "Ask the Agent"
> chat tab needs Ollama.

### 3. Generate the synthetic dataset
```bash
python generate_data.py
```
This creates `data/contractors.csv`, `training_logs.csv`, `permits.csv`, `insurance.csv`,
and `toolbox_talks.csv` for 30 synthetic contractors (fixed random seed, so results are
reproducible run-to-run — handy for a demo).

### 4. Run the app
```bash
streamlit run app.py
```
Open the URL Streamlit prints (usually http://localhost:8501).

## Using it

- **Access Readiness Checklist tab** — full table, color-coded CLEARED/NOT CLEARED,
  filterable by site and status, downloadable as CSV.
- **Contractor Detail tab** — pick a contractor, see the pass/fail reason for each of
  the four categories (training, permits, insurance, toolbox talk), the weighted score,
  and any upcoming-expiry warning.
- **Ask the Agent tab** — free-text questions, e.g.:
  - "Is C007 cleared for site access?"
  - "Who is not cleared at Site B - Offshore Platform?"
  - "Which contractors have something expiring in the next 10 days?"
  - "Give me a summary for Site A."

You can also run the agent standalone from a terminal for a quick sanity check:
```bash
python agent.py
```

## Compliance rules encoded (`rules.py`)

| Category  | Passes when |
|-----------|-------------|
| Training  | All 5 required trainings (H2S Safety, Fire Watch, Confined Space, Working at Heights, First Aid) are marked completed **and** not expired |
| Permits   | At least one permit with status `Active` **and** expiry date on/after today |
| Insurance | A policy exists, coverage ≥ minimum required, **and** not expired |
| Toolbox   | Attended the most recent toolbox talk **and** it was within the last 30 days |

A contractor's overall status is `CLEARED` only if **all four** categories pass. The
weighted score (Training 35 / Permits 30 / Insurance 25 / Toolbox 10) gives a graded
view for contractors who are close to full compliance rather than a flat yes/no.

## Troubleshooting

**`ollama serve` fails with `bind: Only one usage of each socket address...`**
Ollama is already running as a background service (normal on Windows/Mac installs) — you
don't need to start it manually. Confirm with `ollama list`; if that works, skip straight
to `ollama pull llama3.1` and then run the app.

**Sidebar shows "Ollama not detected"**
- Confirm `ollama list` works in a terminal.
- Confirm you've pulled a model: `ollama pull llama3.1`.
- Look for the Ollama icon in the system tray / menu bar and check it's running.

**"Ask the Agent" tab errors or times out**
The first response after starting Ollama can be slow while it loads the model into
memory. Subsequent questions are faster. If it still fails, check the terminal running
`app.py` for the underlying error — `agent.py` surfaces connection issues as a plain-text
message in the chat instead of crashing the app.

## From demo to real-time production

The rule engine (`rules.py`) is already architected the right way for a real deployment:
it's instant and deterministic, so a real access-control decision would never wait on an
LLM or risk a hallucinated answer — only the conversational "Ask the Agent" tab touches
the LLM at all. Getting from this demo to an actual production, real-time system would
mainly mean adding infrastructure around that core, not rethinking it:

| Area | Demo (this repo) | Production |
|------|-------------------|------------|
| Data source | Static CSVs, fake data | Live sync/API from the real LMS, permit-to-work, insurance, and toolbox-talk systems, into a real database |
| Trigger | Manual dashboard lookup | Automatic check at badge swipe / turnstile / kiosk, calling `evaluate_contractor()` directly |
| Serving | Streamlit + in-process cache | A small backend API (e.g. FastAPI) wrapping `rules.py`, with Streamlit as one client/dashboard on top of it |
| LLM availability | Local Ollama on one machine | Optional for the chat/explanation layer only — gate decisions keep working even if it's down |
| Audit trail | None — stateless | Persisted log of every check, decision, and any manual override, with who/when/why |
| Security | Plain CSVs, no auth | Encrypted storage, access control, and proper handling of contractor PII/insurance data |

## Files

| File | Purpose |
|------|---------|
| `generate_data.py` | Synthetic data generator (Faker, fixed seed) |
| `rules.py` | Deterministic compliance rule engine — the ground truth |
| `agent.py` | Agentic tool-calling layer on top of `rules.py`, via local Ollama LLM |
| `app.py` | Streamlit UI: checklist, contractor detail, agent chat |
| `requirements.txt` | Python dependencies |
