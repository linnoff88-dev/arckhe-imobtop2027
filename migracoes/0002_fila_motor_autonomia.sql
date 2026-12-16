-- 0002 — Fila persistente, saída idempotente (outbox), fila morta, alertas, motor e autonomia.

-- ---------------------------------------------------------------- fila
create table imob.tarefa (
  id bigint generated always as identity primary key,
  empresa_id uuid not null references imob.empresa(id),
  tipo text not null,
  chave text not null,                     -- idempotência: mesma (empresa, tipo, chave) = mesma tarefa
  payload jsonb not null default '{}'::jsonb,
  estado text not null default 'pendente' check (estado in ('pendente','rodando','feita','morta')),
  tentativas int not null default 0,
  max_tentativas int not null default 5,
  tempo_limite_s int not null default 60,
  proxima_em timestamptz not null default now(),
  iniciada_em timestamptz,
  batimento_em timestamptz,
  worker text,
  erro text,
  criado_em timestamptz not null default now(),
  feita_em timestamptz,
  unique (empresa_id, tipo, chave)
);
create index tarefa_pronta on imob.tarefa (proxima_em) where estado = 'pendente';

create table imob.tarefa_morta (
  id bigint generated always as identity primary key,
  empresa_id uuid not null references imob.empresa(id),
  tarefa_id bigint not null references imob.tarefa(id),
  tipo text not null,
  erro text,
  tentativas int not null,
  morta_em timestamptz not null default now()
);

-- Saída para o mundo (mensagem, aviso). O envio real só acontece uma vez por (empresa, chave).
create table imob.saida (
  id bigint generated always as identity primary key,
  empresa_id uuid not null references imob.empresa(id),
  chave text not null,
  canal text not null,
  destino text not null,
  conteudo jsonb not null,
  estado text not null default 'pendente' check (estado in ('pendente','enviando','enviada','falhou','bloqueada')),
  recibo text,
  criado_em timestamptz not null default now(),
  enviada_em timestamptz,
  unique (empresa_id, chave)
);

create table imob.alerta (
  id bigint generated always as identity primary key,
  empresa_id uuid not null references imob.empresa(id),
  nivel text not null check (nivel in ('info','aviso','critico')),
  origem text not null,
  mensagem text not null,
  referencia text,
  criado_em timestamptz not null default now(),
  visto boolean not null default false
);

-- ---------------------------------------------------------------- motor
create table imob.orcamento (
  empresa_id uuid not null references imob.empresa(id),
  agente text not null default '*',
  limite_dia_centavos bigint not null,
  limite_mes_centavos bigint not null,
  primary key (empresa_id, agente)
);

create table imob.uso_modelo (
  id bigint generated always as identity primary key,
  empresa_id uuid not null references imob.empresa(id),
  agente text not null,
  perfil text not null,
  provedor text not null,
  modelo text not null,
  config_hash text not null,
  tokens_entrada int not null,
  tokens_saida int not null,
  custo_centavos numeric(12,4) not null,
  conversa_ref text,
  criado_em timestamptz not null default now()
);
create index uso_modelo_dia on imob.uso_modelo (empresa_id, criado_em);

-- ---------------------------------------------------------------- autonomia
create table imob.autonomia (
  empresa_id uuid not null references imob.empresa(id),
  automacao text not null,
  nivel smallint not null check (nivel between 1 and 5),
  versao int not null default 1,
  alterado_por text not null,
  alterado_em timestamptz not null default now(),
  primary key (empresa_id, automacao)
);

create table imob.aprovacao (
  id bigint generated always as identity primary key,
  empresa_id uuid not null references imob.empresa(id),
  automacao text not null,
  acao jsonb not null,
  estado text not null default 'pendente' check (estado in ('pendente','aprovada','rejeitada','expirada')),
  pedido_em timestamptz not null default now(),
  decidido_por text,
  decidido_em timestamptz,
  motivo text
);

-- Execuções em sombra (AL3 / quarentena): o que teria sido feito, sem efeito.
create table imob.sombra (
  id bigint generated always as identity primary key,
  empresa_id uuid not null references imob.empresa(id),
  automacao text not null,
  versao text not null,
  acao jsonb not null,
  criado_em timestamptz not null default now()
);

do $$
declare t text;
begin
  foreach t in array array['tarefa','tarefa_morta','saida','alerta','orcamento','uso_modelo','autonomia','aprovacao','sombra'] loop
    execute format('alter table imob.%I enable row level security', t);
    execute format('alter table imob.%I force row level security', t);
    execute format('create policy %I on imob.%I using (empresa_id = imob.app_empresa()) with check (empresa_id = imob.app_empresa())', t || '_empresa', t);
  end loop;
end $$;

-- ---------------------------------------------------------------- funções do worker
-- O worker não tem empresa fixa: pega a próxima tarefa de qualquer empresa por esta função,
-- e depois processa DENTRO do contexto da empresa da tarefa.
create or replace function imob.fila_pegar(p_worker text, p_tipos text[] default null)
returns table(id bigint, empresa_id uuid, tipo text, chave text, payload jsonb, tentativas int)
language plpgsql security definer set search_path = imob, pg_catalog as $$
begin
  return query
  update imob.tarefa t
     set estado = 'rodando', tentativas = t.tentativas + 1, iniciada_em = now(),
         batimento_em = now(), worker = p_worker
   where t.id = (
     select x.id from imob.tarefa x
       join imob.empresa e on e.id = x.empresa_id and e.ativa
      where x.estado = 'pendente' and x.proxima_em <= now()
        and (p_tipos is null or x.tipo = any(p_tipos))
      order by x.proxima_em, x.id
      for update of x skip locked limit 1)
  returning t.id, t.empresa_id, t.tipo, t.chave, t.payload, t.tentativas;
end $$;

-- Varredor do vigia: tarefa 'rodando' sem batimento além do tempo limite volta para a fila
-- (ou morre, se já gastou as tentativas). Devolve quantas recuperou e quantas matou.
create or replace function imob.fila_varrer()
returns table(recuperadas int, mortas int)
language plpgsql security definer set search_path = imob, pg_catalog as $$
declare v_rec int := 0; v_mor int := 0; r record;
begin
  for r in select * from imob.tarefa
            where estado = 'rodando' and batimento_em < now() - make_interval(secs => tempo_limite_s)
            for update skip locked loop
    if r.tentativas >= r.max_tentativas then
      update imob.tarefa set estado = 'morta', erro = coalesce(erro,'') || ' | sem batimento (worker caiu)' where id = r.id;
      insert into imob.tarefa_morta(empresa_id, tarefa_id, tipo, erro, tentativas)
      values (r.empresa_id, r.id, r.tipo, 'sem batimento (worker caiu)', r.tentativas);
      insert into imob.alerta(empresa_id, nivel, origem, mensagem, referencia)
      values (r.empresa_id, 'critico', 'vigia', 'tarefa morta: ' || r.tipo, 'tarefa:' || r.id);
      v_mor := v_mor + 1;
    else
      update imob.tarefa set estado = 'pendente', worker = null, proxima_em = now() where id = r.id;
      v_rec := v_rec + 1;
    end if;
  end loop;
  return query select v_rec, v_mor;
end $$;

-- Batimento do próprio vigia (vigiar o vigia). Global, sem empresa.
create table imob.vigia_batimento (
  nome text primary key,
  em timestamptz not null
);
alter table imob.vigia_batimento enable row level security;
alter table imob.vigia_batimento force row level security;
-- sem política: só por funções.

create or replace function imob.vigia_bater(p_nome text) returns void
language sql security definer set search_path = imob, pg_catalog as $$
  insert into imob.vigia_batimento(nome, em) values (p_nome, now())
  on conflict (nome) do update set em = excluded.em
$$;

create or replace function imob.vigia_ultimo(p_nome text) returns timestamptz
language sql stable security definer set search_path = imob, pg_catalog as $$
  select em from imob.vigia_batimento where nome = p_nome
$$;

reset role;
alter function imob.fila_pegar(text, text[]) owner to imob_sistema;
alter function imob.fila_varrer() owner to imob_sistema;
alter function imob.vigia_bater(text) owner to imob_sistema;
alter function imob.vigia_ultimo(text) owner to imob_sistema;
set role imob_dono;
