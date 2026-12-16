-- 0006 — Domínio do MVP: imóveis, CRM, agenda, conversas e canais.
-- btree_gist é criada no esquema imob por scripts/migrar.py (superusuário).

-- ================================================================ imóveis
create table imob.imovel (
  id uuid primary key default gen_random_uuid(),
  empresa_id uuid not null references imob.empresa(id),
  codigo text not null,                                  -- código da imobiliária (referência do anúncio)
  finalidade text not null check (finalidade in ('venda','locacao','ambos')),
  tipo text not null check (tipo in ('apartamento','casa','sobrado','terreno','sala','loja','galpao','chacara','outro')),
  titulo text not null,
  descricao text not null default '',
  cidade text not null,
  bairro text not null,
  endereco text,
  preco_venda numeric(14,2) check (preco_venda > 0),
  preco_aluguel numeric(12,2) check (preco_aluguel > 0),
  condominio numeric(10,2) check (condominio >= 0),
  iptu numeric(10,2) check (iptu >= 0),
  quartos smallint check (quartos >= 0),
  suites smallint check (suites >= 0),
  banheiros smallint check (banheiros >= 0),
  vagas smallint check (vagas >= 0),
  area_m2 numeric(10,2) check (area_m2 > 0),
  status text not null default 'disponivel' check (status in ('disponivel','reservado','vendido','alugado','inativo')),
  origem text not null default 'manual' check (origem in ('manual','planilha','xml','api')),
  url text,
  criado_em timestamptz not null default now(),
  atualizado_em timestamptz not null default now(),
  busca tsvector generated always as (
    to_tsvector('portuguese', coalesce(titulo,'') || ' ' || coalesce(descricao,'') || ' ' || coalesce(bairro,'') || ' ' || coalesce(cidade,''))
  ) stored,
  unique (empresa_id, codigo),
  check ((finalidade = 'venda' and preco_venda is not null) or (finalidade = 'locacao' and preco_aluguel is not null)
         or (finalidade = 'ambos' and preco_venda is not null and preco_aluguel is not null))
);
create index imovel_busca on imob.imovel using gin (busca);
create index imovel_filtro on imob.imovel (empresa_id, status, finalidade, cidade, bairro);

create table imob.imovel_foto (
  id bigint generated always as identity primary key,
  empresa_id uuid not null references imob.empresa(id),
  imovel_id uuid not null references imob.imovel(id) on delete cascade,
  url text not null,
  ordem smallint not null default 0
);

create table imob.imovel_historico (
  id bigint generated always as identity primary key,
  empresa_id uuid not null references imob.empresa(id),
  imovel_id uuid not null references imob.imovel(id) on delete cascade,
  campo text not null,
  de text,
  para text,
  autor text not null,
  em timestamptz not null default now()
);

-- Histórico automático de preço e status (C4.04). Autor vem de app.ator (definido pela aplicação).
create or replace function imob.imovel_registrar_historico() returns trigger
language plpgsql as $$
declare c text; v_de text; v_para text; v_autor text := coalesce(nullif(current_setting('app.ator', true), ''), 'desconhecido');
begin
  foreach c in array array['preco_venda','preco_aluguel','condominio','iptu','status'] loop
    execute format('select ($1).%I::text, ($2).%I::text', c, c) into v_de, v_para using old, new;
    if v_de is distinct from v_para then
      insert into imob.imovel_historico(empresa_id, imovel_id, campo, de, para, autor)
      values (new.empresa_id, new.id, c, v_de, v_para, v_autor);
    end if;
  end loop;
  new.atualizado_em := now();
  return new;
end $$;
create trigger imovel_historico before update on imob.imovel
  for each row execute function imob.imovel_registrar_historico();

create table imob.importacao (
  id bigint generated always as identity primary key,
  empresa_id uuid not null references imob.empresa(id),
  origem text not null check (origem in ('planilha','xml')),
  arquivo text not null,
  arquivo_hash text not null,
  novos int not null default 0,
  atualizados int not null default 0,
  sem_mudanca int not null default 0,
  rejeitados int not null default 0,
  duplicados int not null default 0,
  indisponibilizados int not null default 0,
  relatorio jsonb not null default '[]'::jsonb,
  autor text not null,
  em timestamptz not null default now()
);

-- ================================================================ CRM
create table imob.contato (
  id uuid primary key default gen_random_uuid(),
  empresa_id uuid not null references imob.empresa(id),
  nome text,
  telefone text check (telefone ~ '^[0-9]{10,15}$'),
  email text,
  origem text not null,
  descadastrado boolean not null default false,
  descadastrado_em timestamptz,
  criado_em timestamptz not null default now(),
  unique (empresa_id, telefone)
);

create table imob.consentimento (
  id bigint generated always as identity primary key,
  empresa_id uuid not null references imob.empresa(id),
  contato_id uuid not null references imob.contato(id),
  finalidade text not null check (finalidade in ('atendimento','marketing','lembretes')),
  concedido boolean not null,
  origem text not null,
  em timestamptz not null default now()
);

create table imob.corretor (
  id uuid primary key default gen_random_uuid(),
  empresa_id uuid not null references imob.empresa(id),
  usuario_id uuid references imob.usuario(id),
  nome text not null,
  telefone text,
  telegram_chat_id text,
  ativo boolean not null default true,
  recebe_leads boolean not null default true,
  ultimo_lead_em timestamptz,
  criado_em timestamptz not null default now()
);

create table imob.lead (
  id uuid primary key default gen_random_uuid(),
  empresa_id uuid not null references imob.empresa(id),
  contato_id uuid not null references imob.contato(id),
  corretor_id uuid references imob.corretor(id),
  etapa text not null default 'novo' check (etapa in ('novo','qualificado','visita_agendada','visitou','proposta','negociacao','ganho','perdido')),
  origem text not null,
  roleta_motivo text,
  motivo_perda text,
  criado_em timestamptz not null default now(),
  atualizado_em timestamptz not null default now(),
  primeira_resposta_em timestamptz
);
create unique index lead_aberto_unico on imob.lead (empresa_id, contato_id) where etapa not in ('ganho','perdido');

create table imob.necessidade (
  lead_id uuid primary key references imob.lead(id) on delete cascade,
  empresa_id uuid not null references imob.empresa(id),
  finalidade text check (finalidade in ('venda','locacao')),
  tipos text[],
  cidade text,
  bairros text[],
  preco_max numeric(14,2),
  quartos_min smallint,
  vagas_min smallint,
  observacoes text,
  atualizado_em timestamptz not null default now()
);

create table imob.lead_evento (
  id bigint generated always as identity primary key,
  empresa_id uuid not null references imob.empresa(id),
  lead_id uuid not null references imob.lead(id) on delete cascade,
  tipo text not null,
  detalhe jsonb not null default '{}'::jsonb,
  autor text not null,
  em timestamptz not null default now()
);

-- ================================================================ conversas e canais
create table imob.conversa (
  id uuid primary key default gen_random_uuid(),
  empresa_id uuid not null references imob.empresa(id),
  contato_id uuid not null references imob.contato(id),
  lead_id uuid references imob.lead(id),
  canal text not null,
  estado text not null default 'ia' check (estado in ('ia','humano','encerrada')),
  humano_usuario_id uuid references imob.usuario(id),
  passos int not null default 0,
  gasto_centavos numeric(12,4) not null default 0,
  iniciada_em timestamptz not null default now(),
  ultima_entrada_em timestamptz,
  ultima_saida_em timestamptz,
  primeira_resposta_em timestamptz
);
create unique index conversa_aberta_unica on imob.conversa (empresa_id, contato_id, canal) where estado <> 'encerrada';

create table imob.mensagem (
  id bigint generated always as identity primary key,
  empresa_id uuid not null references imob.empresa(id),
  conversa_id uuid not null references imob.conversa(id) on delete cascade,
  direcao text not null check (direcao in ('entrada','saida')),
  autor text not null check (autor in ('cliente','ia','humano','sistema')),
  texto text not null,
  midia jsonb,
  canal_msg_id text,
  turno int,
  em timestamptz not null default now(),
  unique (empresa_id, canal_msg_id)
);

create table imob.recomendacao (
  id bigint generated always as identity primary key,
  empresa_id uuid not null references imob.empresa(id),
  lead_id uuid not null references imob.lead(id) on delete cascade,
  imovel_id uuid not null references imob.imovel(id),
  conversa_id uuid references imob.conversa(id),
  em timestamptz not null default now(),
  unique (lead_id, imovel_id)
);

create table imob.duvida (
  id bigint generated always as identity primary key,
  empresa_id uuid not null references imob.empresa(id),
  conversa_id uuid references imob.conversa(id),
  pergunta text not null,
  motivo text not null,
  estado text not null default 'aberta' check (estado in ('aberta','respondida')),
  em timestamptz not null default now()
);

-- Evento cru recebido de canal (webhook), com chave de idempotência.
create table imob.evento_entrada (
  id bigint generated always as identity primary key,
  empresa_id uuid not null references imob.empresa(id),
  canal text not null,
  chave text not null,
  corpo jsonb not null,
  recebido_em timestamptz not null default now(),
  unique (empresa_id, canal, chave)
);

-- Configuração de canal por empresa. O identificador (phone_number_id, instância, chave do widget)
-- é como a ENTRADA descobre a empresa — nunca pelo conteúdo da mensagem.
create table imob.canal_config (
  id bigint generated always as identity primary key,
  empresa_id uuid not null references imob.empresa(id),
  canal text not null check (canal in ('site','whatsapp_cloud','evolution','telegram')),
  identificador text not null,
  credencial_cifrada bytea,
  config jsonb not null default '{}'::jsonb,
  ativo boolean not null default true,
  unique (canal, identificador)
);

-- ================================================================ agenda
create table imob.disponibilidade (
  id bigint generated always as identity primary key,
  empresa_id uuid not null references imob.empresa(id),
  corretor_id uuid not null references imob.corretor(id) on delete cascade,
  dia_semana smallint not null check (dia_semana between 0 and 6),  -- 0 = domingo
  inicio time not null,
  fim time not null check (fim > inicio)
);

create table imob.visita (
  id uuid primary key default gen_random_uuid(),
  empresa_id uuid not null references imob.empresa(id),
  lead_id uuid not null references imob.lead(id),
  imovel_id uuid not null references imob.imovel(id),
  corretor_id uuid not null references imob.corretor(id),
  inicio timestamptz not null,
  fim timestamptz not null check (fim > inicio),
  estado text not null default 'agendada' check (estado in ('agendada','confirmada','realizada','cancelada','nao_compareceu')),
  lembrete_enviado_em timestamptz,
  criado_em timestamptz not null default now(),
  -- C6.03: o mesmo corretor nunca tem duas visitas ativas sobrepostas (garantido pelo banco).
  constraint visita_sem_conflito exclude using gist (
    corretor_id with =, tstzrange(inicio, fim) with &&
  ) where (estado in ('agendada','confirmada'))
);

-- ================================================================ RLS
do $$
declare t text;
begin
  foreach t in array array['imovel','imovel_foto','imovel_historico','importacao','contato','consentimento','corretor',
                           'lead','necessidade','lead_evento','conversa','mensagem','recomendacao','duvida',
                           'evento_entrada','canal_config','disponibilidade','visita'] loop
    execute format('alter table imob.%I enable row level security', t);
    execute format('alter table imob.%I force row level security', t);
    execute format('create policy %I on imob.%I using (empresa_id = imob.app_empresa()) with check (empresa_id = imob.app_empresa())', t || '_empresa', t);
  end loop;
end $$;

-- Entrada de canal: descobre a empresa pelo identificador do canal (sem contexto ainda).
reset role;
create or replace function imob.canal_resolver(p_canal text, p_identificador text)
returns table(empresa_id uuid, config jsonb)
language sql stable security definer set search_path = imob, pg_catalog as $$
  select c.empresa_id, c.config from imob.canal_config c join imob.empresa e on e.id = c.empresa_id
   where c.canal = p_canal and c.identificador = p_identificador and c.ativo and e.ativa
$$;
alter function imob.canal_resolver(text, text) owner to imob_sistema;
set role imob_dono;
