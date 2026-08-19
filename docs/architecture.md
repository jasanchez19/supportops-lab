# Architecture

SupportOps Lab keeps every decision local and inspectable. Five JSON files define the operating
workspace; the Python package validates and analyzes them without a database, network request, or
model API.

```mermaid
flowchart TB
  subgraph Inputs[Public synthetic contracts]
    Policy[Policy]
    Tickets[Tickets and events]
    Articles[Knowledge articles]
    Playbooks[Diagnostic playbooks]
    Sessions[Recorded observations]
  end
  Inputs --> Loader[Loader and referential validation]
  Loader --> Triage[Priority, queue, and knowledge match]
  Loader --> SLA[SLA state at fixed report time]
  Loader --> Diagnostics[Ordered diagnostic evaluation]
  Triage --> Analysis[Unified analysis object]
  SLA --> Analysis
  Diagnostics --> Analysis
  Analysis --> JSON[JSON]
  Analysis --> Markdown[Markdown]
  Analysis --> HTML[Responsive HTML]
```

## Module boundaries

1. `loader.py` owns parsing, schema checks, enumerated states, timestamp validation, duplicate IDs,
   referential integrity, and policy completeness.
2. `triage.py` applies the impact-and-urgency matrix, security overrides, category routing, and visible
   knowledge-term matching.
3. `lifecycle.py` defines accepted event kinds and derives status from events visible at a snapshot.
4. `sla.py` measures response and resolution targets at an explicit timestamp.
5. `diagnostics.py` compares observations with ordered checks and respects continue, stop, and escalate
   boundaries.
6. `analysis.py` joins those results with the original audit timeline and calculates the operating
   summary.
7. `reporting.py` renders one analysis object as JSON, Markdown, and self-contained HTML.
8. `cli.py` exposes validation, report generation, and one-session diagnostic inspection.

The public Python seam is `load_workspace()` followed by `analyze_workspace()`. Callers receive a
JSON-ready dictionary, so another interface can replace the CLI without changing triage or diagnostic
rules.

## Deliberate constraints

- No external dependencies at runtime
- No hidden configuration or environment variables
- Fixed sample report time for repeatable results
- No automatic production actions
- No opaque semantic scoring

These constraints make the repository easy to audit. They are not a blueprint for production ticket
storage or identity administration.
