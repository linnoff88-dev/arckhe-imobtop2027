-- 0005 — Quarentena de versões (troca de modelo, esforço, instruções ou regra crítica).
-- Versão em quarentena roda só em sombra (AL3) até ser liberada por humano.
create table imob.quarentena (
  empresa_id uuid not null references imob.empresa(id),
  automacao text not null,
  versao text not null,
  motivo text not null,
  estado text not null default 'ativa' check (estado in ('ativa','liberada','descartada')),
  iniciada_por text not null,
  iniciada_em timestamptz not null default now(),
  decidida_por text,
  decidida_em timestamptz,
  primary key (empresa_id, automacao, versao)
);
alter table imob.quarentena enable row level security;
alter table imob.quarentena force row level security;
create policy quarentena_empresa on imob.quarentena
  using (empresa_id = imob.app_empresa()) with check (empresa_id = imob.app_empresa());

alter table imob.aprovacao add column sugestao boolean not null default false;
alter table imob.sombra add column motivo text;
