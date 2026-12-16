-- 0012 — Marcador da última mensagem do cliente que um turno leu (revisão T1.13). Antes o turno pegava
-- "entradas depois da última saída"; uma mensagem que chegava durante o turno ficava com id menor que a
-- resposta e nunca era atendida.
alter table imob.conversa add column entrada_lida bigint not null default 0;
update imob.conversa c set entrada_lida = coalesce(
  (select max(m.id) from imob.mensagem m where m.conversa_id = c.id and m.direcao = 'entrada'
     and m.id < coalesce((select max(s.id) from imob.mensagem s where s.conversa_id = c.id and s.direcao = 'saida'), 0)), 0);
