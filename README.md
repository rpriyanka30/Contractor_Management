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
```bash
pip install -r requirements.txt
```

### 2. Install Ollama (free, local, one-time)
Download from **https://ollama.com** (Windows/Mac/Linux installers available), then:
```bash
ollama serve            # starts the local model server (leave running)
ollama pull llama3.1    # downloads a tool-capable model, ~4-5 GB, one-time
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

## Files

| File | Purpose |
|------|---------|
| `generate_data.py` | Synthetic data generator (Faker, fixed seed) |
| `rules.py` | Deterministic compliance rule engine — the ground truth |
| `agent.py` | Agentic tool-calling layer on top of `rules.py`, via local Ollama LLM |
| `app.py` | Streamlit UI: checklist, contractor detail, agent chat |
| `requirements.txt` | Python dependencies |
