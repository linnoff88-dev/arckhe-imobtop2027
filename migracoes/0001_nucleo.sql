-- 0001 — Núcleo multiempresa: empresas, usuários, módulos, trilha de auditoria.
-- Roda como imob_dono (dono das tabelas, NOBYPASSRLS). Toda tabela de negócio:
--   empresa_id + ENABLE + FORCE ROW LEVEL SECURITY + política por app_empresa().
-- Sem contexto (SET LOCAL app.empresa_id), app_empresa() é NULL e nenhuma linha passa.

-- pgcrypto é criada no esquema imob por scripts/migrar.py (superusuário).

create or replace function imob.app_empresa() returns uuid
language sql stable as $$
  select nullif(current_setting('app.empresa_id', true), '')::uuid
$$;

-- ---------------------------------------------------------------- empresa
create table imob.empresa (
  id uuid primary key default gen_random_uuid(),
  slug text not null unique check (slug ~ '^[a-z0-9-]{2,40}$'),
  nome text not null,
  ativa boolean not null default true,
  demo boolean not null default false,
  criado_em timestamptz not null default now()
);
alter table imob.empresa enable row level security;
alter table imob.empresa force row level security;
create policy empresa_propria on imob.empresa
  using (id = imob.app_empresa()) with check (id = imob.app_empresa());

-- ---------------------------------------------------------------- usuário
create table imob.usuario (
  id uuid primary key default gen_random_uuid(),
  empresa_id uuid not null references imob.empresa(id),
  email text not null unique check (email = lower(email)),
  nome text not null,
  senha_hash text not null,
  papel text not null check (papel in ('dono','gestor','corretor','leitura')),
  ativo boolean not null default true,
  criado_em timestamptz not null default now()
);

-- ---------------------------------------------------------------- módulos
-- Catálogo global (sem empresa_id): só leitura para a aplicação.
create table imob.modulo (
  id text primary key,
  nome text not null,
  versao text not null
);
alter table imob.modulo enable row level security;
alter table imob.modulo force row level security;
create policy modulo_leitura on imob.modulo for select using (true);

create table imob.empresa_modulo (
  empresa_id uuid not null references imob.empresa(id),
  modulo_id text not null references imob.modulo(id),
  ligado boolean not null default true,
  alterado_em timestamptz not null default now(),
  primary key (empresa_id, modulo_id)
);

-- ---------------------------------------------------------------- auditoria
-- Trilha somente de inserção, com sequência e hash encadeado por empresa (padrão sb-vend).
create table imob.auditoria (
  id bigint generated always as identity primary key,
  empresa_id uuid not null references imob.empresa(id),
  seq bigint not null,
  ator text not null,
  acao text not null,
  alvo text,
  detalhe jsonb not null default '{}'::jsonb,
  em timestamptz not null default now(),
  hash text not null,
  hash_anterior text,
  unique (empresa_id, seq)
);

-- Políticas padrão para as tabelas por empresa.
do $$
declare t text;
begin
  foreach t in array array['usuario','empresa_modulo','auditoria'] loop
    execute format('alter table imob.%I enable row level security', t);
    execute format('alter table imob.%I force row level security', t);
    execute format('create policy %I on imob.%I using (empresa_id = imob.app_empresa()) with check (empresa_id = imob.app_empresa())', t || '_empresa', t);
  end loop;
end $$;

-- Auditoria: a aplicação lê (da própria empresa) mas só escreve por imob.auditar().
create or replace function imob.auditar(p_empresa uuid, p_ator text, p_acao text, p_alvo text, p_detalhe jsonb default '{}'::jsonb)
returns bigint language plpgsql security definer set search_path = imob, pg_catalog as $$
declare v_seq bigint; v_ant text; v_hash text; v_id bigint;
begin
  perform pg_advisory_xact_lock(hashtext('auditoria:' || p_empresa::text));
  select seq, hash into v_seq, v_ant from imob.auditoria where empresa_id = p_empresa order by seq desc limit 1;
  v_seq := coalesce(v_seq, 0) + 1;
  v_hash := encode(digest(coalesce(v_ant,'') || p_empresa::text || v_seq::text || p_ator || p_acao || coalesce(p_alvo,'') || p_detalhe::text, 'sha256'), 'hex');
  insert into imob.auditoria(empresa_id, seq, ator, acao, alvo, detalhe, hash, hash_anterior)
  values (p_empresa, v_seq, p_ator, p_acao, p_alvo, p_detalhe, v_hash, v_ant) returning id into v_id;
  return v_id;
end $$;

-- Funções que atravessam empresas pertencem a imob_sistema (BYPASSRLS, sem login).
reset role;
alter function imob.auditar(uuid, text, text, text, jsonb) owner to imob_sistema;
set role imob_dono;

-- ---------------------------------------------------------------- login
-- O login acontece antes de se saber a empresa: busca por e-mail via função controlada.
create or replace function imob.login_buscar(p_email text)
returns table(id uuid, empresa_id uuid, senha_hash text, papel text, ativo boolean, empresa_ativa boolean)
language sql stable security definer set search_path = imob, pg_catalog as $$
  select u.id, u.empresa_id, u.senha_hash, u.papel, u.ativo, e.ativa
    from imob.usuario u join imob.empresa e on e.id = u.empresa_id
   where u.email = lower(p_email)
$$;

-- ---------------------------------------------------------------- operador global
-- Operadores da plataforma (painel global). Sem empresa_id; a aplicação não lê esta tabela.
create table imob.operador (
  id uuid primary key default gen_random_uuid(),
  email text not null unique check (email = lower(email)),
  nome text not null,
  senha_hash text not null,
  ativo boolean not null default true
);
alter table imob.operador enable row level security;
alter table imob.operador force row level security;
-- nenhuma política: só funções de imob_sistema acessam.

create or replace function imob.operador_buscar(p_email text)
returns table(id uuid, senha_hash text, ativo boolean)
language sql stable security definer set search_path = imob, pg_catalog as $$
  select o.id, o.senha_hash, o.ativo from imob.operador o where o.email = lower(p_email)
$$;

reset role;
alter function imob.login_buscar(text) owner to imob_sistema;
alter function imob.operador_buscar(text) owner to imob_sistema;
set role imob_dono;
