-- 0011 — Sessão de operador conferida no banco a cada requisição (revisão T1.13): operador removido ou
-- desativado perde o painel global na hora, e token assinado para um id inexistente não entra.
create or replace function imob.operador_ativo(p_id uuid)
returns boolean
language sql stable security definer set search_path = imob, pg_catalog as $$
  select coalesce((select o.ativo from imob.operador o where o.id = p_id), false)
$$;

reset role;
alter function imob.operador_ativo(uuid) owner to imob_sistema;
set role imob_dono;
