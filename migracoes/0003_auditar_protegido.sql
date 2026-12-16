-- 0003 — imob.auditar() não pode escrever na trilha de OUTRA empresa.
-- Com contexto de empresa, p_empresa tem de ser a do contexto. Sem contexto, só papéis que não são o app
-- (painel global, superusuário) podem auditar.
-- Função de imob_sistema: substituída como superusuário.
reset role;
create or replace function imob.auditar(p_empresa uuid, p_ator text, p_acao text, p_alvo text, p_detalhe jsonb default '{}'::jsonb)
returns bigint language plpgsql security definer set search_path = imob, pg_catalog as $$
declare v_seq bigint; v_ant text; v_hash text; v_id bigint; v_ctx uuid := imob.app_empresa();
begin
  if v_ctx is not null and v_ctx <> p_empresa then
    raise exception 'auditar: empresa % fora do contexto', p_empresa using errcode = '42501';
  end if;
  if v_ctx is null and session_user = 'imob_app' then
    raise exception 'auditar: app sem contexto de empresa' using errcode = '42501';
  end if;
  perform pg_advisory_xact_lock(hashtext('auditoria:' || p_empresa::text));
  select a.seq, a.hash into v_seq, v_ant from imob.auditoria a where a.empresa_id = p_empresa order by a.seq desc limit 1;
  v_seq := coalesce(v_seq, 0) + 1;
  v_hash := encode(imob.digest(coalesce(v_ant,'') || p_empresa::text || v_seq::text || p_ator || p_acao || coalesce(p_alvo,'') || p_detalhe::text, 'sha256'), 'hex');
  insert into imob.auditoria(empresa_id, seq, ator, acao, alvo, detalhe, hash, hash_anterior)
  values (p_empresa, v_seq, p_ator, p_acao, p_alvo, p_detalhe, v_hash, v_ant) returning id into v_id;
  return v_id;
end $$;
alter function imob.auditar(uuid, text, text, text, jsonb) owner to imob_sistema;
set role imob_dono;
