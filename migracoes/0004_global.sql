-- 0004 — Painel global: só por funções, cada acesso a dado de empresa grava na trilha (C1.08).
-- Executáveis apenas por imob_global (permissoes.sql revoga do imob_app).
reset role;

create or replace function imob.global_empresas()
returns table(id uuid, slug text, nome text, ativa boolean, demo boolean, criado_em timestamptz,
              usuarios bigint, modulos_ligados bigint, alertas_abertos bigint, tarefas_mortas bigint)
language sql stable security definer set search_path = imob, pg_catalog as $$
  select e.id, e.slug, e.nome, e.ativa, e.demo, e.criado_em,
         (select count(*) from imob.usuario u where u.empresa_id = e.id),
         (select count(*) from imob.empresa_modulo m where m.empresa_id = e.id and m.ligado),
         (select count(*) from imob.alerta a where a.empresa_id = e.id and not a.visto),
         (select count(*) from imob.tarefa_morta t where t.empresa_id = e.id)
    from imob.empresa e order by e.criado_em
$$;

create or replace function imob.global_criar_empresa(p_operador text, p_slug text, p_nome text,
                                                     p_email text, p_nome_dono text, p_senha_hash text,
                                                     p_demo boolean default false)
returns uuid language plpgsql security definer set search_path = imob, pg_catalog as $$
declare v_id uuid;
begin
  insert into imob.empresa(slug, nome, demo) values (p_slug, p_nome, p_demo) returning id into v_id;
  insert into imob.usuario(empresa_id, email, nome, senha_hash, papel)
  values (v_id, lower(p_email), p_nome_dono, p_senha_hash, 'dono');
  insert into imob.empresa_modulo(empresa_id, modulo_id)
  select v_id, m.id from imob.modulo m where m.id = 'nucleo';
  perform imob.auditar(v_id, p_operador, 'global.criar_empresa', p_slug);
  return v_id;
end $$;

create or replace function imob.global_ativar_empresa(p_operador text, p_empresa uuid, p_ativa boolean)
returns void language plpgsql security definer set search_path = imob, pg_catalog as $$
begin
  update imob.empresa set ativa = p_ativa where id = p_empresa;
  if not found then raise exception 'empresa inexistente' using errcode = 'P0002'; end if;
  perform imob.auditar(p_empresa, p_operador, case when p_ativa then 'global.ativar' else 'global.desativar' end, 'empresa');
end $$;

create or replace function imob.global_ligar_modulo(p_operador text, p_empresa uuid, p_modulo text, p_ligado boolean)
returns void language plpgsql security definer set search_path = imob, pg_catalog as $$
begin
  insert into imob.empresa_modulo(empresa_id, modulo_id, ligado) values (p_empresa, p_modulo, p_ligado)
  on conflict (empresa_id, modulo_id) do update set ligado = excluded.ligado, alterado_em = now();
  perform imob.auditar(p_empresa, p_operador, case when p_ligado then 'global.ligar_modulo' else 'global.desligar_modulo' end, p_modulo);
end $$;

-- Leitura de dado de empresa pelo operador: sempre auditada.
create or replace function imob.global_usuarios(p_operador text, p_empresa uuid)
returns table(id uuid, email text, nome text, papel text, ativo boolean)
language plpgsql security definer set search_path = imob, pg_catalog as $$
begin
  perform imob.auditar(p_empresa, p_operador, 'global.ler', 'usuarios');
  return query select u.id, u.email, u.nome, u.papel, u.ativo from imob.usuario u where u.empresa_id = p_empresa order by u.email;
end $$;

create or replace function imob.global_criar_operador(p_email text, p_nome text, p_senha_hash text)
returns uuid language sql security definer set search_path = imob, pg_catalog as $$
  insert into imob.operador(email, nome, senha_hash) values (lower(p_email), p_nome, p_senha_hash)
  on conflict (email) do update set senha_hash = excluded.senha_hash, nome = excluded.nome
  returning id
$$;

alter function imob.global_empresas() owner to imob_sistema;
alter function imob.global_criar_empresa(text, text, text, text, text, text, boolean) owner to imob_sistema;
alter function imob.global_ativar_empresa(text, uuid, boolean) owner to imob_sistema;
alter function imob.global_ligar_modulo(text, uuid, text, boolean) owner to imob_sistema;
alter function imob.global_usuarios(text, uuid) owner to imob_sistema;
alter function imob.global_criar_operador(text, text, text) owner to imob_sistema;
set role imob_dono;
