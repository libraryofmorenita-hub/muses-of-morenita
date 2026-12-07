-- The Workshop: active projects people can watch and join.
-- workshop holds one row per active project (its public phase line, this
-- week's work and the open asks); workshop_updates is its dated build log.
-- Both are readable by anyone; only the service role writes.

create table if not exists public.workshop (
  project_id    uuid primary key references public.projects(id) on delete cascade,
  title         text not null,
  deck          text,
  now_text      text,
  phases        jsonb not null default '[]'::jsonb,   -- [{title, detail}]
  current_phase int  not null default 1,
  asks          jsonb not null default '[]'::jsonb,   -- [{title, body, subject?, url?, label?}]
  repo_url      text,
  image_url     text,
  sort_order    int  not null default 0,
  published     boolean not null default true,
  updated_at    timestamptz not null default now()
);

create table if not exists public.workshop_updates (
  id         uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects(id) on delete cascade,
  posted_on  date not null,
  body       text not null,
  image_url  text,
  created_at timestamptz not null default now()
);
create index if not exists workshop_updates_project_idx on public.workshop_updates (project_id, posted_on desc);

alter table public.workshop enable row level security;
alter table public.workshop_updates enable row level security;

drop policy if exists workshop_public_read on public.workshop;
create policy workshop_public_read on public.workshop for select using (published);

drop policy if exists workshop_updates_public_read on public.workshop_updates;
create policy workshop_updates_public_read on public.workshop_updates for select
  using (exists (select 1 from public.workshop w where w.project_id = workshop_updates.project_id and w.published));

grant select on public.workshop, public.workshop_updates to anon, authenticated;
