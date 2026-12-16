"""make semear-demo: (re)cria a empresa de DEMONSTRAÇÃO com dados 100% sintéticos.

- 120 imóveis gerados (semente fixa) e carregados pelo importador XML (VRSync) — exercita o caminho real
- 5 corretores com usuário, agenda de seg–sáb 9h–18h e Telegram fictício
- 40 leads criados por conversas reais (orquestrador + modelo simulado, sem rede), em etapas variadas
- logins: dono@demo.local / gestor@demo.local / corretor1..5@demo.local com a senha DEMO_SENHA do .env
Recriar apaga SÓ a empresa 'demo'.
"""
from __future__ import annotations

import random
import sys
import uuid
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import psycopg  # noqa: E402
from psycopg.rows import dict_row  # noqa: E402

from modulos.atendimento import orquestrador as orq  # noqa: E402
from modulos.atendimento import simulado  # noqa: E402
from modulos.crm import servicos as crm  # noqa: E402
from modulos.imoveis import importacao  # noqa: E402
from modulos.nucleo import db  # noqa: E402
from modulos.nucleo.auth import hash_senha  # noqa: E402
from modulos.nucleo.config import dsn, env  # noqa: E402
from modulos.vigia.fila import processar_uma  # noqa: E402

R = random.Random(2027)
BAIRROS = {"Batel": 11500, "Água Verde": 9800, "Bigorrilho": 10800, "Centro": 7600, "Cabral": 9900, "Juvevê": 10200,
           "Portão": 7800, "Santa Felicidade": 8200, "Ecoville": 9500, "Cristo Rei": 9000, "Bacacheri": 7900, "Mercês": 8800}
TIPOS = [("apartamento", "Residential / Apartment", 0.6), ("casa", "Residential / Home", 0.25),
         ("sobrado", "Residential / Sobrado", 0.1), ("sala", "Commercial / Office", 0.05)]
NOMES = ["Ana", "Bruno", "Carla", "Diego", "Elisa", "Fábio", "Gabriela", "Heitor", "Isabela", "João", "Karina", "Lucas",
         "Mariana", "Nicolas", "Olívia", "Pedro", "Quésia", "Rafael", "Sofia", "Tiago"]
SOBRENOMES = ["Silva", "Souza", "Oliveira", "Pereira", "Costa", "Rodrigues", "Almeida", "Lima", "Gomes", "Ribeiro"]
PEDIDOS = ["Oi, quero comprar apartamento de 2 quartos no {b} até {v} mil",
           "Boa tarde! Procuro casa para comprar no {b}, 3 quartos, até {v} mil",
           "Quero alugar apartamento no {b} até 4 mil",
           "Olá, tem apartamento 3 quartos no {b} até {v} mil?",
           "vocês aceitam permuta?", "quero falar com um corretor"]


def _tipo():
    x, acc = R.random(), 0.0
    for t, vr, p in TIPOS:
        acc += p
        if x <= acc:
            return t, vr
    return TIPOS[0][:2]


def gerar_xml(n=120) -> bytes:
    itens = []
    for i in range(1, n + 1):
        bairro = R.choice(list(BAIRROS))
        tipo, vr = _tipo()
        area = R.randint(45, 90) if tipo == "apartamento" else R.randint(90, 260) if tipo in ("casa", "sobrado") else R.randint(30, 80)
        quartos = 0 if tipo == "sala" else max(1, min(4, area // 35))
        locacao = R.random() < 0.3
        preco = round(BAIRROS[bairro] * area * R.uniform(0.85, 1.15), -3)
        aluguel = round(preco * 0.0045, -1)
        cod = f"{bairro[:2].upper().replace('Á', 'A')}-{i:03d}"
        titulo = f"{tipo.title()} com {quartos} quartos no {bairro}" if quartos else f"{tipo.title()} no {bairro}"
        preco_xml = f"<RentalPrice>{aluguel:.0f}</RentalPrice>" if locacao else f"<ListPrice>{preco:.0f}</ListPrice>"
        itens.append(f"""<Listing><ListingID>{cod}</ListingID><Title>{escape(titulo)}</Title>
<TransactionType>{'For Rent' if locacao else 'For Sale'}</TransactionType>
<Media><Item medium="image">https://demo.imob.local/fotos/{cod}.jpg</Item></Media>
<Details><PropertyType>{vr}</PropertyType><Description>Imóvel fictício de demonstração.</Description>{preco_xml}
<PropertyAdministrationFee>{R.randint(0, 9) * 100}</PropertyAdministrationFee><LivingArea>{area}</LivingArea>
<Bedrooms>{quartos}</Bedrooms><Bathrooms>{max(1, quartos - 1)}</Bathrooms><Garage>{R.randint(0, 3)}</Garage></Details>
<Location><City>Curitiba</City><Neighborhood>{escape(bairro)}</Neighborhood></Location></Listing>""")
    return ('<?xml version="1.0" encoding="UTF-8"?><ListingDataFeed xmlns="http://www.vivareal.com/schemas/1.0/VRSync">'
            "<Listings>" + "".join(itens) + "</Listings></ListingDataFeed>").encode()


def apagar_demo(cx) -> None:
    r = cx.execute("select id from imob.empresa where slug='demo'").fetchone()
    if not r:
        return
    eid = r["id"]
    tabelas = [x["table_name"] for x in cx.execute(
        "select table_name from information_schema.columns where table_schema='imob' and column_name='empresa_id'")]
    for _ in range(len(tabelas) + 1):  # ordem por tentativa: chaves estrangeiras se resolvem em poucas voltas
        restantes = []
        for t in tabelas:
            try:
                with cx.transaction():
                    cx.execute(f"delete from imob.{t} where empresa_id=%s", (eid,))
            except psycopg.errors.ForeignKeyViolation:
                restantes.append(t)
        tabelas = restantes
        if not tabelas:
            break
    cx.execute("delete from imob.empresa where id=%s", (eid,))


def main() -> int:
    simulado.instalar()
    senha = env("DEMO_SENHA", "demo-senha-123")
    h = hash_senha(senha)
    with psycopg.connect(dsn("super"), autocommit=True, row_factory=dict_row) as cx:
        apagar_demo(cx)
        eid = cx.execute("""insert into imob.empresa(slug,nome,demo,config) values ('demo','Imobiliária Demonstração',true,
            '{"roleta":"vez","fuso":"America/Sao_Paulo","visita_min":60,"lembrete_horas":24,"juntar_s":3,"motor_perfil":"simulado"}')
            returning id""").fetchone()["id"]
        cx.execute("insert into imob.empresa_modulo(empresa_id,modulo_id) select %s, id from imob.modulo", (eid,))
        cx.execute("insert into imob.orcamento(empresa_id,agente,limite_dia_centavos,limite_mes_centavos) values (%s,'*',5000,100000)", (eid,))
        cx.execute("insert into imob.autonomia(empresa_id,automacao,nivel,alterado_por) values (%s,'responder_cliente',5,'semear-demo'), (%s,'agendar_visita',5,'semear-demo')", (eid, eid))
        cx.execute("""insert into imob.canal_config(empresa_id,canal,identificador,config) values
                      (%s,'site','demo-widget','{}'), (%s,'whatsapp_cloud','demo-pn','{}')""", (eid, eid))
        for email, nome, papel in (("dono@demo.local", "Dona Demo", "dono"), ("gestor@demo.local", "Gestor Demo", "gestor")):
            cx.execute("insert into imob.usuario(empresa_id,email,nome,senha_hash,papel) values (%s,%s,%s,%s,%s)",
                       (eid, email, nome, h, papel))
        for i in range(1, 6):
            uid = cx.execute("insert into imob.usuario(empresa_id,email,nome,senha_hash,papel) values (%s,%s,%s,%s,'corretor') returning id",
                             (eid, f"corretor{i}@demo.local", f"Corretor {NOMES[i]}", h)).fetchone()["id"]
            cid = cx.execute("""insert into imob.corretor(empresa_id,usuario_id,nome,telefone,telegram_chat_id,criado_em)
                                values (%s,%s,%s,%s,%s, now() + make_interval(secs => %s)) returning id""",
                             (eid, uid, f"Corretor {NOMES[i]}", f"55419990001{i:02d}", f"demo-tg-{i}", i)).fetchone()["id"]
            for d in range(1, 7):
                cx.execute("insert into imob.disponibilidade(empresa_id,corretor_id,dia_semana,inicio,fim) values (%s,%s,%s,'09:00','18:00')",
                           (eid, cid, d))
    with db.empresa(eid) as cx:
        r = importacao.importar(cx, eid, "carteira-demo.xml", gerar_xml(), "semear-demo")
    # 40 leads por conversa real (site e WhatsApp simulado), sem rede
    for i in range(40):
        bairro = R.choice(list(BAIRROS))
        texto = R.choice(PEDIDOS).format(b=bairro, v=R.choice([500, 700, 900, 1200]))
        canal, ident = ("site", "demo-widget") if i % 3 == 0 else ("whatsapp_cloud", "demo-pn")
        ref = uuid.uuid4().hex if canal == "site" else f"55419{R.randint(80000000, 99999999)}"
        nome = f"{R.choice(NOMES)} {R.choice(SOBRENOMES)}"
        orq.receber(orq.Entrada(canal, ident, ref, f"demo-{i}", texto, nome))
    with psycopg.connect(dsn("super"), autocommit=True) as cx:
        cx.execute("update imob.tarefa set proxima_em=now() where empresa_id=%s and estado='pendente' and tipo='atendimento.turno'", (eid,))
    while processar_uma(["atendimento.turno"]) is not None:
        pass
    with db.empresa(eid) as cx:
        # Demonstração não tem número real de WhatsApp: as respostas ficam registradas e a saída é bloqueada.
        cx.execute("""update imob.saida set estado='bloqueada', recibo='demo: canal simulado'
                      where canal='whatsapp_cloud' and estado='pendente'""")
        # 8 visitas nos próximos dias, a partir de imóveis recomendados nas conversas
        from modulos.agenda import servicos as ag
        import datetime as dt
        recs = cx.execute("""select distinct on (r.lead_id) r.lead_id, r.imovel_id, l.corretor_id from imob.recomendacao r
                             join imob.lead l on l.id = r.lead_id join imob.imovel i on i.id = r.imovel_id
                             where i.status = 'disponivel' and l.corretor_id is not null order by r.lead_id, r.id limit 8""").fetchall()
        for j, rc in enumerate(recs):
            for tentativa in range(12):
                dia = dt.date.today() + dt.timedelta(days=1 + (j + tentativa) // 3)
                livres = ag.horarios_livres(cx, rc["corretor_id"], dia)
                if livres:
                    try:
                        with cx.transaction():
                            ag.agendar(cx, eid, rc["lead_id"], rc["imovel_id"], livres[j % len(livres)], "semear-demo")
                        break
                    except ag.AgendaErro:
                        continue
        leads = cx.execute("select id from imob.lead where etapa not in ('visita_agendada') order by criado_em").fetchall()
        for i, l in enumerate(leads):
            etapa = ["proposta", "negociacao", "ganho", "perdido", None, None, None][i % 7]
            if etapa:
                crm.mudar_etapa(cx, eid, l["id"], etapa, "semear-demo", "preço acima do orçamento" if etapa == "perdido" else None)
        n = cx.execute("""select (select count(*) from imob.imovel) as imoveis, (select count(*) from imob.corretor) as corretores,
                                 (select count(*) from imob.lead) as leads, (select count(*) from imob.visita) as visitas""").fetchone()
    print(f"visitas agendadas: {n['visitas']}")
    db.fechar_pools()
    print(f"importação: novos={r['novos']} rejeitados={r['rejeitados']}")
    print(f"demo: {n['imoveis']} imóveis, {n['corretores']} corretores, {n['leads']} leads")
    print("logins: dono@demo.local, gestor@demo.local, corretor1..5@demo.local (senha: DEMO_SENHA do .env)")
    return 0 if (n["imoveis"], n["corretores"], n["leads"]) == (120, 5, 40) else 1


if __name__ == "__main__":
    raise SystemExit(main())
