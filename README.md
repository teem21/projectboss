# Projectboss

AI-powered project management platform. Users describe what they want to build, and Alex K (Claude Opus) orchestrates specialist agents via OpenClaw to generate tasks, architecture plans, design specs, and marketing strategies.

## Architecture

```
User Input
    ↓
Alex K (Claude Opus) — Intent Classifier + Task Decomposer
    ↓
OpenClaw Agent Framework (Parallel | Sequential | Collaborative)
    ↓
Design · Backend · Frontend · Marketing · QA Agents
    ↓
Artifacts: Tasks, Docs, Architecture Plans
```

## Tech Stack

| Layer       | Technology |
|-------------|------------|
| Frontend    | Next.js 14+, TypeScript, Tailwind CSS, Zustand, React Query |
| Backend     | Python 3.11+, FastAPI, asyncio |
| AI          | Claude Opus 4 (orchestrator), Claude Sonnet 4 (agents) |
| Database    | Supabase (PostgreSQL + Auth + Realtime + Storage) |
| Deployment  | Vercel (frontend), Railway (backend) |

## Quick Start

### Prerequisites
- Node.js 20+
- Python 3.11+
- Supabase account
- Anthropic API key

### 1. Clone and configure

```bash
git clone <repo>
cd projectboss
```

**Backend:**
```bash
cp backend/.env.example backend/.env
# Fill in: ANTHROPIC_API_KEY, SUPABASE_URL, SUPABASE_SERVICE_KEY
```

**Frontend:**
```bash
cp projectboss-web/.env.local.example projectboss-web/.env.local
# Fill in: NEXT_PUBLIC_SUPABASE_URL, NEXT_PUBLIC_SUPABASE_ANON_KEY
```

### 2. Run the database migration

Copy `backend/migrations/001_initial_schema.sql` into the Supabase SQL editor and run it.

### 3. Start the backend

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
# → http://localhost:8000
# → http://localhost:8000/docs  (OpenAPI)
```

### 4. Start the frontend

```bash
cd projectboss-web
npm install
npm run dev
# → http://localhost:3000
```

### 5. Or use Docker

```bash
docker-compose up
```

## Project Structure

```
projectboss/
├── projectboss-web/          # Next.js frontend
│   └── src/
│       ├── app/              # App Router pages
│       ├── components/       # UI components
│       ├── stores/           # Zustand stores
│       ├── lib/              # API client, WebSocket, Supabase
│       └── types/            # Shared TypeScript types
├── backend/
│   ├── main.py               # FastAPI entry point
│   ├── core/                 # Config, auth, middleware, orchestrator
│   ├── agents/               # OpenClaw integration + specialist agents
│   ├── api/                  # REST + WebSocket route handlers
│   ├── models/               # Pydantic schemas
│   ├── services/             # Document analysis
│   ├── migrations/           # SQL migrations
│   └── tests/                # Unit + integration tests
├── blueprint/                # Architecture & skill reference docs
├── docker-compose.yml
└── README.md
```

## Specialist Agents

| Agent      | Produces |
|------------|----------|
| Design     | UI specs, component specs, WCAG audit, user flows |
| Backend    | OpenAPI 3.0 spec, DB schema, architecture plan |
| Frontend   | React components, routing, state management |
| Marketing  | Content calendar, SEO strategy, launch plan |
| QA         | Test cases, acceptance criteria, quality checklist |

## Execution Modes

- **Parallel** — all agents run simultaneously (`asyncio.gather`)
- **Sequential** — pipeline, each agent receives previous output
- **Collaborative** — shared workspace with up to 3 consensus iterations

## Adding a New Agent

See `blueprint/skill-documentation.md` → Agent Customization Guide.

1. Create `backend/agents/specialists/my_agent.py` extending `BaseAgent`
2. Add tool names to `agents/tool_registry.py`
3. Register in `agents/openclaw_integration.py`
4. Add to frontend agent selector in `src/app/dashboard/[projectId]/agents/page.tsx`

## License

MIT
