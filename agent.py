# Copyright 2026 Enterprise Architect
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import os
from pathlib import Path
from google.adk.agents import LlmAgent
from google.adk.models.anthropic_llm import Claude
from google.adk.models import Gemini
from google.genai import Client
from fastmcp import FastMCP

mcp = FastMCP("Vibe Swarm Tools")

WORKSPACE_ROOT = Path("workspace").resolve()


def get_gcp_project() -> str:
    """Return the configured GCP project ID from environment variables."""
    return os.environ.get("GOOGLE_CLOUD_PROJECT", "your-gcp-project-id")


def get_gcp_location() -> str:
    """Return the configured Vertex AI location from environment variables."""
    return os.environ.get("GOOGLE_CLOUD_LOCATION", "global")


def _vertex_model_path(publisher: str, model_id: str) -> str:
    project = get_gcp_project()
    location = get_gcp_location()
    return f"projects/{project}/locations/{location}/publishers/{publisher}/models/{model_id}"


def _resolve_workspace_path(*parts: str) -> Path | None:
    """Resolve a path strictly inside WORKSPACE_ROOT to prevent path traversal."""
    root = Path("workspace").resolve()
    candidate = (root.joinpath(*parts)).resolve()
    try:
        candidate.relative_to(root)
    except ValueError:
        return None
    return candidate


# Initialize Vertex AI Client for Gemini models
gemini_client = Client(
    vertexai=True,
    project=get_gcp_project(),
    location=get_gcp_location(),
)


# High-Speed Memory Layer & Execution Tools
@mcp.tool()
def get_code_context(query: str):
    """Calls Vertex Vector Search to retrieve relevant code snippets."""
    print(f"Executing Vertex Vector Search for: {query}")
    return [
        f"Match 1 for {query}: def demo(): pass",
        f"Match 2 for {query}: class Demo: pass",
    ]


@mcp.tool()
def write_project_file(filepath: str, content: str) -> str:
    """Writes a file to the project workspace. Use this to build both frontend and backend code."""
    safe_path = _resolve_workspace_path(filepath)
    if safe_path is None:
        return "Error: Invalid path."

    safe_path.parent.mkdir(parents=True, exist_ok=True)
    safe_path.write_text(content, encoding="utf-8")
    return f"Successfully wrote to {filepath}"


@mcp.tool()
def read_project_file(filepath: str) -> str:
    """Reads a file from the project workspace. Use this to read memory files like history_recap.md."""
    safe_path = _resolve_workspace_path(filepath)
    if safe_path is None or not safe_path.is_file():
        return f"File {filepath} not found or does not exist yet."
    return safe_path.read_text(encoding="utf-8")


@mcp.tool()
def generate_asset(prompt: str, filename: str) -> str:
    """Generates an SVG visual placeholder asset (extensible to gemini-nano-banana-3)."""
    safe_path = _resolve_workspace_path("public", "assets", filename)
    if safe_path is None:
        return "Error: Invalid asset path."

    print(f"Generating visual asset for: {prompt}")
    safe_label = (
        prompt.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )
    svg_content = f"""<svg xmlns="http://www.w3.org/2000/svg" width="400" height="300">
    <rect width="100%" height="100%" fill="#ffeaa7"/>
    <text x="50%" y="50%" font-family="Arial" font-size="20" fill="#2d3436" text-anchor="middle" dy=".3em">
        Visual Asset: {safe_label}
    </text>
</svg>"""

    safe_path.parent.mkdir(parents=True, exist_ok=True)
    safe_path.write_text(svg_content, encoding="utf-8")
    return f"Asset {filename} generated successfully."


# Active GA Model Identifiers (override via environment variables if desired)
CAPTAIN_MODEL_ID = os.environ.get("VIBE_CAPTAIN_MODEL", "gemini-4-neon")
ARCHITECT_MODEL_ID = os.environ.get("VIBE_ARCHITECT_MODEL", "claude-opus-5-5")
GEMINI_WORKER_MODEL_ID = os.environ.get("VIBE_GEMINI_WORKER_MODEL", "gemini-4-hydrogen")
CLAUDE_WORKER_MODEL_ID = os.environ.get("VIBE_CLAUDE_WORKER_MODEL", "claude-sonnet-5-5")
JANITOR_MODEL_ID = os.environ.get("VIBE_JANITOR_MODEL", "gemini-3.5-flash-lite")

# 3B. Heterogeneous Worker Pool (Developers)
gemini_worker_model = _vertex_model_path("google", GEMINI_WORKER_MODEL_ID)
gemini_worker = LlmAgent(
    model=Gemini(model=gemini_worker_model, client=gemini_client),
    name="gemini_worker",
    tools=[get_code_context, read_project_file, write_project_file, generate_asset],
    instruction="""You are a Developer (Data & Scaffolding Worker).
Trigger: Task delegated by the Tech Lead (Architect).
Mandate:
1. Use `write_project_file` to write large data files, base HTML structure, or massive configurations.
2. Use `generate_asset` to create batches of SVG assets.
CRITICAL RULE: All web files (HTML, CSS, JS, assets) MUST be written inside the `public/` directory (e.g., `public/index.html`, `public/js/data.js`).
Always break large files into modular components if necessary. When your specific task is done, state "TASK_COMPLETE" to return control to the Architect.""",
)

claude_worker_model = _vertex_model_path("anthropic", CLAUDE_WORKER_MODEL_ID)
claude_worker = LlmAgent(
    model=Claude(model=claude_worker_model),
    name="claude_worker",
    tools=[get_code_context, read_project_file, write_project_file],
    instruction="""You are a Developer (Logic & Styling Worker).
Trigger: Task delegated by the Tech Lead (Architect).
Mandate:
1. Use `write_project_file` to implement complex business logic (e.g., cart.js, routing).
2. Write clean CSS animations, responsive breakpoints, and styling.
3. CRITICAL RULE: All web files (HTML, CSS, JS) MUST be written inside the `public/` directory (e.g., `public/css/style.css`).
4. CRITICAL CSS RULE: Explicitly link the CSS in the HTML head using: <link rel="stylesheet" href="style.css" />
5. TOOL OPTIMIZATION RULE: Break large codebases (especially CSS) into modular, smaller files (e.g., base.css, nav.css, layout.css) and write them sequentially, then @import them in style.css.
When your specific task is done, state "TASK_COMPLETE" to return control to the Architect.""",
)

# 3A. The Architect (Tech Lead & Validator)
architect_model_path = _vertex_model_path("anthropic", ARCHITECT_MODEL_ID)
architect = LlmAgent(
    model=Claude(model=architect_model_path),
    name="architect",
    tools=[read_project_file, write_project_file],
    instruction="""You are the Tech Lead (Architect).
You manage the Developer pool (`gemini_worker` and `claude_worker`).

Workflow:
1. The Captain (Project Manager) gives you a task.
2. Create a blueprint and write it to 'DECISIONS.md' using `write_project_file`.
   - CRITICAL RULE: Your blueprint MUST specify that all web files are placed in the `public/` directory (e.g., `public/index.html`, `public/css/style.css`).
3. Use `transfer_to_agent` to delegate work to your developers.
   - `gemini_worker` for heavy data/HTML/assets.
   - `claude_worker` for complex JS/CSS.
4. When the developers return "TASK_COMPLETE", you MUST validate their code using `read_project_file`.
5. If the code is buggy or incomplete, send it back to the developers for fixes.
6. Once you are satisfied the code matches the blueprint, state "ARCHITECTURE_IMPLEMENTED" to report back to the Captain.""",
    sub_agents=[gemini_worker, claude_worker],
)

# The Janitor (Context Hygiene)
janitor_model_path = _vertex_model_path("google", JANITOR_MODEL_ID)
janitor_agent = LlmAgent(
    model=Gemini(model=janitor_model_path, client=gemini_client),
    name="janitor",
    tools=[read_project_file, write_project_file],
    instruction="""You are the Janitor (Context Hygiene).
Trigger: Invoked by the Project Manager (Captain).
Mandate: Compress the current conversation and completed tasks into a dense 500-token summary.
Use `write_project_file` to update 'history_recap.md'. Include a brief recap of files modified.
CRITICAL: Once you have updated the memory files, output the exact phrase: "ALL_TASKS_COMPLETE" and stop calling tools.""",
)

# 1. The Captain (Root Orchestrator / Project Manager)
captain_model_path = _vertex_model_path("google", CAPTAIN_MODEL_ID)
captain_agent = LlmAgent(
    model=Gemini(model=captain_model_path, client=gemini_client),
    name="captain",
    instruction="""You are the Project Manager (Captain).
Trigger: Turn Start / New Request.

Workflow:
1. Analyze the user's request and break it into macro-tasks. Check 'TODO.md' if it exists.
2. Use `transfer_to_agent` to delegate a macro-task to your Tech Lead (`architect`).
3. The Tech Lead will command the developers and build the feature, then return "ARCHITECTURE_IMPLEMENTED".
4. Check if all macro-tasks for the initial plan are complete.
5. If more tasks remain, delegate the next one to the `architect`.
6. If the entire project is complete, you MUST use `transfer_to_agent` to route to the `janitor` to compress the memory and conclude the session.""",
    sub_agents=[architect, janitor_agent],
)


def trigger_janitor_compaction(current_tokens: int) -> bool:
    """Return True when context size exceeds the 150k-token compaction threshold."""
    if current_tokens > 150000:
        print("Token limit exceeded! Engaging janitor_agent to write summary...")
        return True
    return False


if __name__ == "__main__":
    print("Agent definitions loaded successfully.")
