-- 0007 — Comparação de texto sem acento e sem caixa (bairro "São João" = "sao joao").
-- unaccent é criada no esquema imob por scripts/migrar.py (superusuário).
create or replace function imob.unaccent_ci(t text) returns text
language sql immutable parallel safe set search_path = imob, pg_catalog as $$
  select lower(imob.unaccent('imob.unaccent'::regdictionary, coalesce(t, '')))
$$;
