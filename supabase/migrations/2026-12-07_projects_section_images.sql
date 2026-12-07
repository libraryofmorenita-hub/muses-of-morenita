-- A photo under a story section. Keys: problem, process, outcome, credits.
-- Each value is a path or URL, or {"src": ..., "alt": ...}.
alter table public.projects add column if not exists section_images jsonb not null default '{}'::jsonb;
