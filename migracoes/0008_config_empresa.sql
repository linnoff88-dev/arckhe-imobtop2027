-- 0008 — Configuração por empresa (regra da roleta, fuso, duração de visita, horário de atendimento).
alter table imob.empresa add column config jsonb not null default
  '{"roleta": "vez", "fuso": "America/Sao_Paulo", "visita_min": 60, "lembrete_horas": 24}'::jsonb;
