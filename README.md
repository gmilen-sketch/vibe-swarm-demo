# Vibe Agentic Swarm Demo (`v1.1.0`)

[![Release](https://img.shields.io/badge/Release-v1.1.0-brightgreen.svg)](VERSION)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776ab.svg)](https://www.python.org/)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)

A heterogeneous multi-agent software generation reference application built on **Google's Agent Development Kit (ADK)**, **FastMCP**, **FastAPI Server-Sent Events (SSE)**, and **Vertex AI**. Five specialized agents running across active general-availability **Gemini 4**, **Gemini 3.5 Flash-Lite**, and **Claude 5.5** models collaborate to plan, scaffold, style, validate, and summarize interactive web apps inside an isolated live-preview workspace.

---

## Architecture & Orchestration Flow

```mermaid
flowchart TD
    User["Browser UI / Client (POST /chat SSE)"] --> FastAPI["FastAPI Server (main.py)\nFail-Closed Basic Auth + 429 Backoff"]
    FastAPI --> Captain["1. Captain (gemini-4-neon)\nMacro-Task Orchestrator"]
    Captain -->|"transfer_to_agent"| Architect["2. Architect (claude-opus-5-5)\nWrites DECISIONS.md + Validates Output"]
    Architect -->|"Data, HTML & SVG"| GemWorker["3. Gemini Worker (gemini-4-hydrogen)\nwrite_project_file / generate_asset"]
    Architect -->|"JS Logic & Modular CSS"| ClaudeWorker["4. Claude Worker (claude-sonnet-5-5)\nwrite_project_file / read_project_file"]
    GemWorker -->|"TASK_COMPLETE"| Architect
    ClaudeWorker -->|"TASK_COMPLETE"| Architect
    Architect -->|"ARCHITECTURE_IMPLEMENTED"| Captain
    Captain -->|"Final Compaction"| Janitor["5. Janitor (gemini-3.5-flash-lite)\nCompresses Context -> history_recap.md"]
    Janitor -->|"ALL_TASKS_COMPLETE"| FastAPI
    GemWorker --> Workspace[("Isolated workspace/public/\nServed Live at /site/index.html")]
    ClaudeWorker --> Workspace
```

### Multi-Agent Roster & Default Models

All five agent model IDs are resolved at startup from environment variables and mapped to Vertex AI publisher paths (`projects/{project}/locations/{location}/publishers/{google|anthropic}/models/{model_id}`):

| Role | Agent Name | Default Model | Override Env Var | Primary Responsibility & Tools |
| :--- | :--- | :--- | :--- | :--- |
| **Project Manager** | `captain` | `gemini-4-neon` | `VIBE_CAPTAIN_MODEL` | Breaks prompts into macro-tasks, tracks `TODO.md`, delegates to `architect`, closes via `janitor` |
| **Tech Lead & Validator** | `architect` | `claude-opus-5-5` | `VIBE_ARCHITECT_MODEL` | Authors `DECISIONS.md`, routes tasks to workers, validates code via `read_project_file` |
| **Data & Scaffolding Worker** | `gemini_worker` | `gemini-4-hydrogen` | `VIBE_GEMINI_WORKER_MODEL` | Writes HTML/data scaffolds (`write_project_file`) and SVG placeholders (`generate_asset`) |
| **Logic & Styling Worker** | `claude_worker` | `claude-sonnet-5-5` | `VIBE_CLAUDE_WORKER_MODEL` | Implements modular JS logic and CSS stylesheets inside `public/` |
| **Context Hygiene** | `janitor` | `gemini-3.5-flash-lite` | `VIBE_JANITOR_MODEL` | Compresses session history into a 500-token `history_recap.md` and emits `ALL_TASKS_COMPLETE` |

---

## Configuration & Environment Variables

| Variable | Required | Default | Description |
| :--- | :---: | :--- | :--- |
| `GOOGLE_CLOUD_PROJECT` | **Yes** | `your-gcp-project-id` | Target Google Cloud project with Vertex AI enabled |
| `GOOGLE_CLOUD_LOCATION` | No | `global` | Vertex AI inference location (`global`, `us-central1`, etc.) |
| `GEMINI_USE_VERTEX` | No | `true` | Routes `google-genai` SDK requests through Vertex AI ADC |
| `VIBE_USERNAME` | No | `admin` | HTTP Basic Auth username for all routes except `/health` |
| `VIBE_PASSWORD` | **Yes** | *(unset — fails closed)* | HTTP Basic Auth password; server returns HTTP `503` if unset |
| `PORT` | No | `8080` | HTTP listen port (honored by both `main.py` and `Dockerfile`) |
| `VIBE_CAPTAIN_MODEL` | No | `gemini-4-neon` | Override Captain orchestrator model ID |
| `VIBE_ARCHITECT_MODEL` | No | `claude-opus-5-5` | Override Architect planner/validator model ID |
| `VIBE_GEMINI_WORKER_MODEL` | No | `gemini-4-hydrogen` | Override Gemini scaffolding worker model ID |
| `VIBE_CLAUDE_WORKER_MODEL` | No | `claude-sonnet-5-5` | Override Claude logic/styling worker model ID |
| `VIBE_JANITOR_MODEL` | No | `gemini-3.5-flash-lite` | Override Janitor context-compaction model ID |

---

## Security & Workspace Containment

- **Fail-Closed Basic Authentication (`main.py`)**: Every endpoint except `GET /health` is guarded by HTTP Basic Auth middleware using constant-time `hmac.compare_digest` comparisons. If `VIBE_PASSWORD` is empty or unset, authenticated endpoints fail closed with HTTP `503` rather than falling back to a default credential.
- **Strict Workspace Path Containment (`agent.py`)**: `_resolve_workspace_path()` canonicalizes every `write_project_file`, `read_project_file`, and `generate_asset` target via `Path.resolve().relative_to(WORKSPACE_ROOT)`, rejecting `..` traversal and absolute path escapes before touching disk.
- **SVG XML Escaping**: `generate_asset()` escapes `&`, `<`, and `>` in prompt text before writing SVG placeholder markup into `workspace/public/assets/`.

---

## HTTP & Streaming API Reference

| Method & Path | Auth | Request / Response Behavior |
| :--- | :---: | :--- |
| `GET /health` | Public | Cloud Run readiness probe; returns `{"status": "healthy"}` |
| `GET /` | Basic | Serves the split-pane Web UI (live `/site/index.html` preview iframe + SSE swarm console) |
| `GET /site/*` | Basic | Serves static HTML/CSS/JS/SVG artifacts generated inside `workspace/public/` |
| `POST /chat` | Basic | Accepts `{"prompt": "...", "session_id": "..."}` and streams `text/event-stream` SSE events (`status`, `session`, `message`, `complete`, `error`) with automatic `429 RESOURCE_EXHAUSTED` retry backoff (`5s, 10s, 20s, 30s, 30s`) |
| `POST /reset` | Basic | Wipes `workspace/` and restores default starter documentation; returns `{"status": "success"}` |

### Example API Calls

```bash
# 1. Health check (no auth required)
curl -fsS http://127.0.0.1:8080/health

# 2. Stream a build turn via SSE
curl -N -u "admin:${VIBE_PASSWORD}" \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Build a responsive SaaS pricing calculator with dark mode"}' \
  http://127.0.0.1:8080/chat

# 3. Reset the generated workspace
curl -fsS -X POST -u "admin:${VIBE_PASSWORD}" http://127.0.0.1:8080/reset
```

---

## Prerequisites

1. **Python 3.12+**
2. **Google Cloud Project** with **Vertex AI API** (`aiplatform.googleapis.com`) enabled and **Anthropic Claude 5.5 models** enabled in Vertex AI Model Garden (or override `VIBE_ARCHITECT_MODEL` / `VIBE_CLAUDE_WORKER_MODEL` to Gemini models).
3. **IAM & Credentials**: Local Application Default Credentials (`gcloud auth application-default login`) or a Cloud Run runtime service account granted `roles/aiplatform.user`.

---

## Quick Start

### Local Development

```bash
git clone https://github.com/gmilen-sketch/vibe-swarm-demo.git
cd vibe-swarm-demo

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

export GOOGLE_CLOUD_PROJECT="your-gcp-project-id"
export GOOGLE_CLOUD_LOCATION="global"
export GEMINI_USE_VERTEX="true"
export VIBE_USERNAME="admin"
export VIBE_PASSWORD="choose-a-strong-password"

python3 main.py
```

Open `http://127.0.0.1:8080` and authenticate with `VIBE_USERNAME` / `VIBE_PASSWORD`.

### Docker

```bash
docker build -t vibe-swarm .
docker run -p 8080:8080 \
  -e GOOGLE_CLOUD_PROJECT="your-gcp-project-id" \
  -e GOOGLE_CLOUD_LOCATION="global" \
  -e GEMINI_USE_VERTEX="true" \
  -e VIBE_USERNAME="admin" \
  -e VIBE_PASSWORD="choose-a-strong-password" \
  -v ~/.config/gcloud:/root/.config/gcloud:ro \
  vibe-swarm
```

### Google Cloud Run Deployment

```bash
gcloud run deploy vibe-swarm-demo \
  --source . \
  --region us-central1 \
  --set-env-vars "GOOGLE_CLOUD_PROJECT=your-gcp-project-id,GOOGLE_CLOUD_LOCATION=global,GEMINI_USE_VERTEX=true,VIBE_USERNAME=admin" \
  --set-secrets "VIBE_PASSWORD=vibe-swarm-password:latest" \
  --memory 1Gi \
  --timeout 600
```

---

## Verification & Unit Tests

Run the offline configuration, security, and path-containment unit test suite (`tests/test_vibe_swarm_config.py`):

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```

---

## Contributing & License

Contributions are welcome; see [CONTRIBUTING.md](CONTRIBUTING.md). Licensed under the Apache License, Version 2.0 — see [LICENSE](LICENSE).
