-- Extra hero photos for a story. When set, the case-study hero rotates
-- through image_url, then these, crossfading every 6 seconds.
alter table public.projects add column if not exists hero_urls text[] not null default '{}';
comment on column public.projects.hero_urls is 'Extra hero photos; when set, the story hero rotates through image_url then these.';
