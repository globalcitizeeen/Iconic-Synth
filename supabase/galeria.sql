-- Galería del Taller Model D en Supabase.
-- Se corre una sola vez en el proyecto: Supabase → SQL Editor → New query → pegar todo → Run.
-- Se puede volver a correr sin romper nada (no borra versiones guardadas).
--
-- Qué arma:
--   builds   una fila por versión: nombre, ciudad, país, cuenta de X, configuración y dónde están sus dos fotos
--   admins   quién puede borrar cualquier versión (vos); ver LEEME.md
--   gallery  carpeta pública con las fotos (JPEG, hasta 300 KB cada una): <id de quien guardó>/<id>.jpg y <id>-thumb.jpg
--
-- Reglas: todos ven la galería; para guardar, la página abre una sesión anónima (sin registrarse) y cada sesión
-- crea y borra solo lo suyo, hasta 10 versiones por hora. Los admins borran cualquier cosa.


-- ============ versiones ============
create table if not exists public.builds (
  id          text primary key check (id ~ '^[A-Za-z0-9_-]{1,64}$'),
  created_at  timestamptz not null default now(),
  uid         uuid default auth.uid(),
  author      text not null check (char_length(author) between 1 and 40),
  origin      text not null default '' check (char_length(origin) <= 40),
  cc          text not null default '' check (cc ~ '^([A-Z]{2})?$'),
  x           text not null default '' check (x ~ '^([A-Za-z0-9_]{1,15})?$'),
  cfg         jsonb not null check (jsonb_typeof(cfg) = 'object' and octet_length(cfg::text) <= 8192),
  shot_view   text not null default 'tres' check (char_length(shot_view) <= 16),
  thumb_path  text check (char_length(thumb_path) <= 160),
  shot_path   text check (char_length(shot_path) <= 160),
  example     boolean not null default false
);
create index if not exists builds_created_at on public.builds (created_at desc);
create index if not exists builds_uid_created_at on public.builds (uid, created_at desc);

-- la página solo lee, crea (con estas columnas; uid, fecha y «ejemplo» los pone la base) y borra
revoke all on public.builds from anon, authenticated;
grant select on public.builds to anon, authenticated;
grant insert (id, author, origin, cc, x, cfg, shot_view, thumb_path, shot_path) on public.builds to authenticated;
grant delete on public.builds to authenticated;


-- ============ admins ============
create table if not exists public.admins (uid uuid primary key);
alter table public.admins enable row level security;
revoke all on public.admins from anon, authenticated;
grant select on public.admins to authenticated;
drop policy if exists "admins: cada uno ve si es admin" on public.admins;
create policy "admins: cada uno ve si es admin" on public.admins
  for select to authenticated using (uid = (select auth.uid()));

create or replace function public.is_gallery_admin() returns boolean
language sql stable security definer set search_path = '' as $$
  select exists (select 1 from public.admins where uid = (select auth.uid()));
$$;
revoke all on function public.is_gallery_admin() from public, anon;
grant execute on function public.is_gallery_admin() to authenticated;


-- ============ reglas de las versiones ============
alter table public.builds enable row level security;

drop policy if exists "builds: todos leen" on public.builds;
create policy "builds: todos leen" on public.builds
  for select to anon, authenticated using (true);

drop policy if exists "builds: cada uno crea las suyas" on public.builds;
create policy "builds: cada uno crea las suyas" on public.builds
  for insert to authenticated
  with check (
    uid = (select auth.uid()) and example = false
    and (thumb_path is null or thumb_path like (select auth.uid())::text || '/%')
    and (shot_path is null or shot_path like (select auth.uid())::text || '/%')
  );

drop policy if exists "builds: borra quien la guardó o un admin" on public.builds;
create policy "builds: borra quien la guardó o un admin" on public.builds
  for delete to authenticated
  using (uid = (select auth.uid()) or (select public.is_gallery_admin()));

-- fecha puesta por la base y tope de 10 versiones por hora por sesión (la página muestra «Probá de nuevo en un rato»)
create or replace function public.builds_before_insert() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  if new.example then return new; end if;   -- solo desde el SQL Editor: la página no puede marcar ejemplos
  new.created_at := now();
  if (select count(*) from public.builds
      where uid = new.uid and created_at > now() - interval '1 hour') >= 10 then
    raise exception 'too_many';
  end if;
  return new;
end $$;
drop trigger if exists builds_before_insert on public.builds;
create trigger builds_before_insert before insert on public.builds
  for each row execute function public.builds_before_insert();


-- ============ fotos ============
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('gallery', 'gallery', true, 307200, array['image/jpeg'])
on conflict (id) do update
  set public = excluded.public, file_size_limit = excluded.file_size_limit, allowed_mime_types = excluded.allowed_mime_types;

-- cuántas fotos subió esta sesión en la última hora (2 por versión; el tope de 24 frena a quien sube sin guardar)
create or replace function public.gallery_uploads_last_hour() returns integer
language sql stable security definer set search_path = '' as $$
  select count(*)::int from storage.objects
  where bucket_id = 'gallery'
    and name like (select auth.uid())::text || '/%'
    and created_at > now() - interval '1 hour';
$$;
revoke all on function public.gallery_uploads_last_hour() from public, anon;
grant execute on function public.gallery_uploads_last_hour() to authenticated;

drop policy if exists "gallery: todos ven las fotos" on storage.objects;
create policy "gallery: todos ven las fotos" on storage.objects
  for select to anon, authenticated using (bucket_id = 'gallery');

drop policy if exists "gallery: cada uno sube a su carpeta" on storage.objects;
create policy "gallery: cada uno sube a su carpeta" on storage.objects
  for insert to authenticated
  with check (
    bucket_id = 'gallery'
    and (storage.foldername(name))[1] = (select auth.uid())::text
    and (select public.gallery_uploads_last_hour()) < 24
  );

drop policy if exists "gallery: borra quien subió o un admin" on storage.objects;
create policy "gallery: borra quien subió o un admin" on storage.objects
  for delete to authenticated
  using (
    bucket_id = 'gallery'
    and ((storage.foldername(name))[1] = (select auth.uid())::text or (select public.is_gallery_admin()))
  );
