-- WP-2: Complete Projectboss database schema
-- Run this in your Supabase SQL editor

-- ── projects ──────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS projects (
  id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name        TEXT NOT NULL,
  description TEXT,
  owner_id    UUID REFERENCES auth.users(id) ON DELETE CASCADE,
  settings    JSONB DEFAULT '{}',
  status      TEXT DEFAULT 'active' CHECK (status IN ('active','archived','deleted')),
  created_at  TIMESTAMPTZ DEFAULT now(),
  updated_at  TIMESTAMPTZ DEFAULT now()
);

-- ── project_members ───────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS project_members (
  id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
  user_id    UUID REFERENCES auth.users(id) ON DELETE CASCADE,
  role       TEXT DEFAULT 'member' CHECK (role IN ('owner','admin','member','viewer')),
  created_at TIMESTAMPTZ DEFAULT now(),
  UNIQUE (project_id, user_id)
);

-- ── tasks ─────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS tasks (
  id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id  UUID REFERENCES projects(id) ON DELETE CASCADE,
  title       TEXT NOT NULL,
  description TEXT,
  status      TEXT DEFAULT 'todo' CHECK (status IN ('todo','in_progress','review','done','blocked')),
  priority    TEXT DEFAULT 'medium' CHECK (priority IN ('low','medium','high','critical')),
  assignee_id UUID REFERENCES auth.users(id),
  agent_source TEXT,
  dependencies UUID[] DEFAULT '{}',
  metadata    JSONB DEFAULT '{}',
  due_date    TIMESTAMPTZ,
  created_at  TIMESTAMPTZ DEFAULT now(),
  updated_at  TIMESTAMPTZ DEFAULT now()
);

-- ── agent_executions ──────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS agent_executions (
  id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id     UUID REFERENCES projects(id) ON DELETE CASCADE,
  agent_name     TEXT NOT NULL,
  execution_mode TEXT CHECK (execution_mode IN ('parallel','sequential','collaborative')),
  task_input     JSONB NOT NULL DEFAULT '{}',
  task_output    JSONB,
  status         TEXT DEFAULT 'pending' CHECK (status IN ('pending','running','completed','failed','cancelled')),
  duration_ms    INTEGER,
  tokens_used    INTEGER,
  error_message  TEXT,
  started_at     TIMESTAMPTZ,
  completed_at   TIMESTAMPTZ,
  created_at     TIMESTAMPTZ DEFAULT now()
);

-- ── shared_workspaces ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS shared_workspaces (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id      UUID REFERENCES projects(id) ON DELETE CASCADE,
  execution_id    UUID REFERENCES agent_executions(id),
  context_data    JSONB DEFAULT '{}',
  contributions   JSONB DEFAULT '[]',
  consensus_state TEXT DEFAULT 'pending' CHECK (consensus_state IN ('pending','iterating','reached','failed')),
  iteration_count INTEGER DEFAULT 0,
  created_at      TIMESTAMPTZ DEFAULT now(),
  updated_at      TIMESTAMPTZ DEFAULT now()
);

-- ── documents ─────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS documents (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id      UUID REFERENCES projects(id) ON DELETE CASCADE,
  name            TEXT NOT NULL,
  file_url        TEXT NOT NULL,
  file_type       TEXT,
  analysis_result JSONB,
  uploaded_by     UUID REFERENCES auth.users(id),
  created_at      TIMESTAMPTZ DEFAULT now()
);

-- ── events ────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS events (
  id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
  event_type TEXT NOT NULL,
  actor      TEXT NOT NULL,
  payload    JSONB DEFAULT '{}',
  created_at TIMESTAMPTZ DEFAULT now()
);

-- ── messages ──────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS messages (
  id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
  role       TEXT NOT NULL CHECK (role IN ('user','assistant','system')),
  content    TEXT NOT NULL,
  metadata   JSONB DEFAULT '{}',
  created_at TIMESTAMPTZ DEFAULT now()
);

-- ── Indexes ───────────────────────────────────────────────────────
CREATE INDEX IF NOT EXISTS idx_tasks_project     ON tasks(project_id);
CREATE INDEX IF NOT EXISTS idx_tasks_status      ON tasks(project_id, status);
CREATE INDEX IF NOT EXISTS idx_tasks_priority    ON tasks(project_id, priority);
CREATE INDEX IF NOT EXISTS idx_agent_exec_project ON agent_executions(project_id);
CREATE INDEX IF NOT EXISTS idx_events_project    ON events(project_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_messages_project  ON messages(project_id, created_at);
CREATE INDEX IF NOT EXISTS idx_documents_project ON documents(project_id);

-- ── Full-text search indexes ──────────────────────────────────────
ALTER TABLE tasks     ADD COLUMN IF NOT EXISTS search_vector tsvector
  GENERATED ALWAYS AS (to_tsvector('english', coalesce(title,'') || ' ' || coalesce(description,''))) STORED;
ALTER TABLE messages  ADD COLUMN IF NOT EXISTS search_vector tsvector
  GENERATED ALWAYS AS (to_tsvector('english', content)) STORED;

CREATE INDEX IF NOT EXISTS idx_tasks_search    ON tasks    USING GIN(search_vector);
CREATE INDEX IF NOT EXISTS idx_messages_search ON messages USING GIN(search_vector);

-- ── Row Level Security ────────────────────────────────────────────
ALTER TABLE projects          ENABLE ROW LEVEL SECURITY;
ALTER TABLE tasks             ENABLE ROW LEVEL SECURITY;
ALTER TABLE agent_executions  ENABLE ROW LEVEL SECURITY;
ALTER TABLE shared_workspaces ENABLE ROW LEVEL SECURITY;
ALTER TABLE documents         ENABLE ROW LEVEL SECURITY;
ALTER TABLE events            ENABLE ROW LEVEL SECURITY;
ALTER TABLE messages          ENABLE ROW LEVEL SECURITY;
ALTER TABLE project_members   ENABLE ROW LEVEL SECURITY;

-- Projects: owners can see their own
CREATE POLICY "owners_see_own_projects" ON projects
  FOR ALL USING (owner_id = auth.uid());

-- Tasks: members of the parent project
CREATE POLICY "members_see_project_tasks" ON tasks
  FOR ALL USING (
    project_id IN (
      SELECT id FROM projects WHERE owner_id = auth.uid()
      UNION
      SELECT project_id FROM project_members WHERE user_id = auth.uid()
    )
  );

-- Replicate pattern for other tables
CREATE POLICY "members_see_executions" ON agent_executions
  FOR ALL USING (
    project_id IN (
      SELECT id FROM projects WHERE owner_id = auth.uid()
      UNION
      SELECT project_id FROM project_members WHERE user_id = auth.uid()
    )
  );

CREATE POLICY "members_see_messages" ON messages
  FOR ALL USING (
    project_id IN (
      SELECT id FROM projects WHERE owner_id = auth.uid()
      UNION
      SELECT project_id FROM project_members WHERE user_id = auth.uid()
    )
  );

CREATE POLICY "members_see_documents" ON documents
  FOR ALL USING (
    project_id IN (
      SELECT id FROM projects WHERE owner_id = auth.uid()
      UNION
      SELECT project_id FROM project_members WHERE user_id = auth.uid()
    )
  );

-- ── Realtime ─────────────────────────────────────────────────────
-- Enable in Supabase dashboard: Table Editor → tasks → Enable Realtime
-- Enable in Supabase dashboard: Table Editor → agent_executions → Enable Realtime
