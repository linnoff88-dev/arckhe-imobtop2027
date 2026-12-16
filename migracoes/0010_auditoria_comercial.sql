-- 0010 — Auditoria comercial por regras. O auditor roda com papel próprio (imob_auditor): lê tudo da
-- empresa do contexto e só ESCREVE em achado_auditoria (C7.03).
create table imob.achado_auditoria (
  id bigint generated always as identity primary key,
  empresa_id uuid not null references imob.empresa(id),
  dia date not null,
  regra text not null,
  gravidade text not null check (gravidade in ('baixa','media','alta')),
  referencia text not null,        -- conversa:<id> | lead:<id> | visita:<id> | tarefa:<id> | duvida:<id>
  evidencia text not null,
  criado_em timestamptz not null default now(),
  unique (empresa_id, dia, regra, referencia)
);
alter table imob.achado_auditoria enable row level security;
alter table imob.achado_auditoria force row level security;
create policy achado_auditoria_empresa on imob.achado_auditoria
  using (empresa_id = imob.app_empresa()) with check (empresa_id = imob.app_empresa());

-- Agendador: lista empresas ativas (só ids) para o worker enfileirar tarefas diárias por empresa.
reset role;
create or replace function imob.empresas_ativas() returns setof uuid
language sql stable security definer set search_path = imob, pg_catalog as $$
  select id from imob.empresa where ativa order by criado_em
$$;
alter function imob.empresas_ativas() owner to imob_sistema;
set role imob_dono;
