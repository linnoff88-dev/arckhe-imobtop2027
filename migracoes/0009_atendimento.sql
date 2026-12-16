-- 0009 — Atendimento: contato identificado por referência externa (sessão do widget, id do canal),
-- fatos usados em cada resposta (auditoria do validador) e motivo de passagem a humano.
alter table imob.contato add column ref_externa text;
create unique index contato_ref_externa on imob.contato (empresa_id, ref_externa) where ref_externa is not null;

alter table imob.mensagem add column fatos jsonb;          -- fatos de ferramenta que sustentam a resposta
alter table imob.mensagem add column validacao text;      -- 'ok' | 'reprovada: ...' | 'fixa'
alter table imob.conversa add column motivo_humano text;
alter table imob.conversa add column turnos int not null default 0;
