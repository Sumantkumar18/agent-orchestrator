# Multi-Agent Orchestrator

## Live Demo

Try the deployed application: **[Multi-Agent Orchestrator](https://agent-orchestrator-free.onrender.com/)**

> The app is hosted on Render's free instance, which may spin down after inactivity. The free PostgreSQL database is temporary, so task data may not be available permanently.

A task-oriented multi-agent application built with **Streamlit**, **LangGraph**, **LiteLLM**, and **Celery**. A supervisor agent routes each task to a researcher, analyst, writer, or human-approval step. Task status and execution traces are stored in PostgreSQL.

## Features

- **Supervisor routing:** Chooses the next agent based on the task and the notes collected so far.
- **Researcher:** Searches Wikipedia or fetches the content of a URL.
- **Analyst:** Evaluates basic arithmetic expressions using a restricted Python AST evaluator.
- **Writer:** Produces the final response from the task, memory, and agent notes.
- **Human approvals:** Escalates tasks that need human input and lets an operator provide guidance before resuming.
- **Task history:** Stores task status, results, and execution traces in PostgreSQL.
- **Background execution:** Uses Celery workers with Redis as the broker and result backend.
- **Optional persistent memory:** Uses ChromaDB for retrieving and storing prior task context.

## Architecture

```text
Browser
  |
  v
Streamlit UI (app/ui.py)
  |                         |
  v                         v
PostgreSQL              Redis queue
                            |
                            v
                       Celery worker
                            |
                            v
                     LangGraph workflow
                   /      |       |      \
             Researcher Analyst  Writer Supervisor
                   |
             Wikipedia / URL

ChromaDB <---- optional task memory
LiteLLM  <---- model API (for example, OpenAI)
```

## Project structure

```text
.
├── app/
│   ├── __init__.py
│   ├── db.py          # PostgreSQL connection and schema setup
│   ├── graph.py       # LangGraph agents and routing
│   ├── llm.py         # LiteLLM model calls
│   ├── memory.py      # ChromaDB memory helpers
│   ├── tasks.py       # Celery application and task execution
│   ├── tools.py       # Wikipedia, URL fetch, and calculator tools
│   └── ui.py          # Streamlit interface
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## Requirements

- Docker Engine and Docker Compose
- An API key for the LLM provider configured through LiteLLM (OpenAI is the default model provider for `gpt-4o-mini`)

## Run locally with Docker Compose

1. Clone the repository:

   ```bash
   git clone https://github.com/Sumantkumar18/agent-orchestrator.git
   cd agent-orchestrator
   ```

2. Create a `.env` file in the project root:

   ```env
   OPENAI_API_KEY=your_openai_api_key
   LLM_MODEL=gpt-4o-mini
   # Optional: set a password for the Streamlit UI
   APP_PASSWORD=change_this_password
   ```

   Do not commit `.env` or expose your API key in source control.

3. Build and start the services:

   ```bash
   docker compose up --build -d
   ```

4. Open the application:

   [http://localhost:8501](http://localhost:8501)

5. Follow worker logs if needed:

   ```bash
   docker compose logs -f ui worker
   ```

6. Stop the services:

   ```bash
   docker compose down
   ```

   To also delete persisted PostgreSQL and ChromaDB data, run `docker compose down -v`. This permanently removes those volumes.

## Configuration

| Variable | Purpose | Default |
|---|---|---|
| `OPENAI_API_KEY` | API key used by LiteLLM with the default model | None |
| `LLM_MODEL` | LiteLLM model identifier | `gpt-4o-mini` |
| `APP_PASSWORD` | Optional password gate for the Streamlit UI | No password gate |
| `DATABASE_URL` | PostgreSQL connection string | Required by the app |
| `REDIS_URL` | Redis broker and Celery result backend URL | Required by the worker |
| `CHROMA_HOST` | ChromaDB hostname | `chroma` |

Docker Compose configures the internal database, Redis, and ChromaDB service addresses for the containers. The `.env` file supplies the model key and optional UI password.

## Deployment notes

This application is more than a standalone Streamlit page: it also needs a PostgreSQL database, Redis, a running Celery worker, and a ChromaDB service. A Streamlit-only hosting deployment will not start the full workflow unless those supporting services are provisioned separately and the corresponding connection variables are configured.

For a single-host deployment that supports all services, Docker Compose is the simplest starting point. Use managed or persistent storage for production data, configure secrets through the hosting provider, and protect the UI with authentication.

## Current limitations

- The researcher currently uses Wikipedia search and basic URL fetching; it is not a general-purpose web search engine.
- The calculator intentionally supports only a limited set of arithmetic operations.
- ChromaDB memory errors are currently handled silently, so memory may be unavailable without stopping task execution.
- The UI password is an optional basic access gate, not a replacement for production-grade authentication.
- Configure persistent volumes and backups before using the system for important workloads.


