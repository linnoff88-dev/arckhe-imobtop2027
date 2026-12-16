-- Reaplicado a cada `make migrar` (idempotente), como superusuário.
-- imob_app: API e workers. Sem BYPASSRLS; só enxerga a empresa do contexto.
grant usage on schema imob to imob_app, imob_global;
grant select, insert, update, delete on all tables in schema imob to imob_app;
grant usage, select on all sequences in schema imob to imob_app;
-- Funções: o padrão do Postgres dá EXECUTE a PUBLIC; tirar e conceder explicitamente.
revoke execute on all functions in schema imob from public;
grant execute on all functions in schema imob to imob_app, imob_global, imob_sistema;
-- Funções do painel global: nunca pelo app.
do $$
declare f record;
begin
  for f in select p.oid::regprocedure as assinatura from pg_proc p join pg_namespace n on n.oid = p.pronamespace
            where n.nspname = 'imob' and p.proname like 'global\_%' loop
    execute format('revoke execute on function %s from imob_app', f.assinatura);
  end loop;
end $$;

-- Trilha de auditoria: leitura da própria empresa; escrita só por imob.auditar().
revoke insert, update, delete on imob.auditoria from imob_app;
-- Catálogo de módulos: só leitura.
revoke insert, update, delete on imob.modulo from imob_app;
-- Operadores da plataforma: invisíveis para a aplicação.
revoke all on imob.operador from imob_app;
revoke all on imob.schema_migracao from imob_app, imob_global;
revoke all on imob.vigia_batimento from imob_app, imob_global;
-- Dono das funções security definer: precisa de acesso às tabelas (BYPASSRLS, sem login).
grant select, insert, update, delete on all tables in schema imob to imob_sistema;
grant usage, select on all sequences in schema imob to imob_sistema;

-- Auditor comercial: lê tudo (com RLS: só a empresa do contexto) e só escreve achados.
grant usage on schema imob to imob_auditor;
grant select on all tables in schema imob to imob_auditor;
revoke select on imob.operador, imob.schema_migracao, imob.vigia_batimento, imob.canal_config from imob_auditor;
grant insert on imob.achado_auditoria to imob_auditor;
grant usage, select on all sequences in schema imob to imob_auditor;
grant execute on function imob.app_empresa() to imob_auditor;
grant execute on function imob.unaccent_ci(text) to imob_auditor;
