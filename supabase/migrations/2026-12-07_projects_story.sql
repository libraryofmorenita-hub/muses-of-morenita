-- Story mode: an ordered list of blocks (h, p, img, pair, sources). When a
-- project has one, its page reads as one article in place of the
-- Problem / Process / Outcome sections.
alter table public.projects add column if not exists story jsonb not null default '[]'::jsonb;
