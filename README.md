# AI GitHub Pull Request Reviewer

An AI-powered code review tool built with Python, the Model Context Protocol (MCP),
GitHub APIs, and a locally hosted Qwen2.5-Coder model through Ollama.

## Phase 1: project foundation

### Requirements

- Python 3.11+
- Git
- Ollama (for later phases)


## Phase 2: MCP Server

The MCP server exposes GitHub operations through three tools:

- get_pull_request
- get_pull_request_files
- get_pull_request_diff

### Install dependencies

```powershell
pip install -r requirements.txt

### Setup (Windows PowerShell)

Create a virtual environment:

```powershell
py -3.11 -m venv .venv


edit
