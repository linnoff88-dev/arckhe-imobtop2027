"""Fixtures comuns. Banco real, mas SEPARADO: os testes usam o banco `imobtop_teste` (criado e migrado
no início da sessão), nunca o de desenvolvimento/demonstração — a fila é global e misturar daria falhas
intermitentes. Cada sessão cria duas empresas próprias (A e B) com uma linha em TODA tabela de negócio."""
from __future__ import annotations

import ipaddress
import json
import os
import socket
import uuid

os.environ["PG_BANCO"] = os.environ.get("IMOB_TESTE_BANCO", "imobtop_teste")  # antes de importar a configuração

import psycopg  # noqa: E402
import pytest  # noqa: E402
from psycopg.rows import dict_row  # noqa: E402

from modulos.nucleo.config import dsn  # noqa: E402


def pytest_sessionstart(session):
    import subprocess
    import sys
    from pathlib import Path
    raiz = Path(__file__).resolve().parents[1]
    r = subprocess.run([sys.executable, str(raiz / "scripts" / "migrar.py")], capture_output=True, text=True,
                       env={**os.environ}, cwd=raiz)
    if r.returncode != 0:
        raise RuntimeError("migração do banco de testes falhou:\n" + r.stderr[-2000:])

# Ordem de inserção (respeita chaves estrangeiras). Apagar = ordem inversa.
TABELAS_EMPRESA = [
    "usuario", "empresa_modulo", "auditoria", "tarefa", "tarefa_morta", "saida", "alerta",
    "orcamento", "uso_modelo", "autonomia", "aprovacao", "sombra", "quarentena",
    "imovel", "imovel_foto", "imovel_historico", "importacao", "contato", "consentimento", "corretor", "lead",
    "necessidade", "lead_evento", "conversa", "mensagem", "recomendacao", "duvida", "evento_entrada",
    "canal_config", "disponibilidade", "visita", "achado_auditoria",
]


def super_cx() -> psycopg.Connection:
    return psycopg.connect(dsn("super"), autocommit=True, row_factory=dict_row)


def semear_empresa(cx: psycopg.Connection, slug: str) -> uuid.UUID:
    """Cria uma empresa com uma linha em cada tabela de negócio (via superusuário)."""
    eid = cx.execute("insert into imob.empresa(slug, nome) values (%s,%s) returning id",
                     (slug, f"Empresa {slug}")).fetchone()["id"]
    cx.execute("insert into imob.modulo(id,nome,versao) values ('nucleo','Núcleo','0.1.0') on conflict do nothing")
    cx.execute("insert into imob.usuario(empresa_id,email,nome,senha_hash,papel) values (%s,%s,%s,'x','dono')",
               (eid, f"dono@{slug}.teste", "Dono"))
    cx.execute("insert into imob.empresa_modulo(empresa_id,modulo_id) values (%s,'nucleo')", (eid,))
    cx.execute("select imob.auditar(%s,'teste','semear','empresa')", (eid,))
    tid = cx.execute("insert into imob.tarefa(empresa_id,tipo,chave) values (%s,'teste.semente','s1') returning id",
                     (eid,)).fetchone()["id"]
    cx.execute("insert into imob.tarefa_morta(empresa_id,tarefa_id,tipo,tentativas) values (%s,%s,'teste.semente',1)",
               (eid, tid))
    cx.execute("insert into imob.saida(empresa_id,chave,canal,destino,conteudo) values (%s,'s1','teste','x',%s)",
               (eid, json.dumps({"texto": "oi"})))
    cx.execute("insert into imob.alerta(empresa_id,nivel,origem,mensagem) values (%s,'info','teste','semente')", (eid,))
    cx.execute("insert into imob.orcamento(empresa_id,limite_dia_centavos,limite_mes_centavos) values (%s,1000,10000)", (eid,))
    cx.execute("""insert into imob.uso_modelo(empresa_id,agente,perfil,provedor,modelo,config_hash,tokens_entrada,
                  tokens_saida,custo_centavos) values (%s,'teste','falso','falso','falso','h',1,1,0)""", (eid,))
    cx.execute("insert into imob.autonomia(empresa_id,automacao,nivel,alterado_por) values (%s,'teste',4,'teste')", (eid,))
    cx.execute("insert into imob.aprovacao(empresa_id,automacao,acao) values (%s,'teste',%s)", (eid, json.dumps({})))
    cx.execute("insert into imob.sombra(empresa_id,automacao,versao,acao) values (%s,'teste','v2',%s)", (eid, json.dumps({})))
    cx.execute("insert into imob.quarentena(empresa_id,automacao,versao,motivo,iniciada_por) values (%s,'teste','v2','semente','teste')", (eid,))
    semear_dominio(cx, eid, slug)
    return eid


def semear_dominio(cx: psycopg.Connection, eid, slug: str) -> None:
    one = lambda q, *a: cx.execute(q, a).fetchone()["id"]  # noqa: E731
    im = one("""insert into imob.imovel(empresa_id,codigo,finalidade,tipo,titulo,cidade,bairro,preco_venda,quartos)
                values (%s,'S1','venda','apartamento','Semente','Cidade','Centro',100000,2) returning id""", eid)
    cx.execute("insert into imob.imovel_foto(empresa_id,imovel_id,url) values (%s,%s,'https://x/1.jpg')", (eid, im))
    cx.execute("insert into imob.imovel_historico(empresa_id,imovel_id,campo,de,para,autor) values (%s,%s,'status','a','b','t')", (eid, im))
    cx.execute("insert into imob.importacao(empresa_id,origem,arquivo,arquivo_hash,autor) values (%s,'xml','a.xml','h','t')", (eid,))
    ct = one("insert into imob.contato(empresa_id,nome,telefone,origem) values (%s,'C','5511999990000','teste') returning id", eid)
    cx.execute("insert into imob.consentimento(empresa_id,contato_id,finalidade,concedido,origem) values (%s,%s,'atendimento',true,'t')", (eid, ct))
    co = one("insert into imob.corretor(empresa_id,nome) values (%s,'Corretor') returning id", eid)
    ld = one("insert into imob.lead(empresa_id,contato_id,corretor_id,origem) values (%s,%s,%s,'teste') returning id", eid, ct, co)
    cx.execute("insert into imob.necessidade(lead_id,empresa_id,finalidade) values (%s,%s,'venda')", (ld, eid))
    cx.execute("insert into imob.lead_evento(empresa_id,lead_id,tipo,autor) values (%s,%s,'criado','t')", (eid, ld))
    cv = one("insert into imob.conversa(empresa_id,contato_id,lead_id,canal) values (%s,%s,%s,'site') returning id", eid, ct, ld)
    cx.execute("insert into imob.mensagem(empresa_id,conversa_id,direcao,autor,texto) values (%s,%s,'entrada','cliente','oi')", (eid, cv))
    cx.execute("insert into imob.recomendacao(empresa_id,lead_id,imovel_id,conversa_id) values (%s,%s,%s,%s)", (eid, ld, im, cv))
    cx.execute("insert into imob.duvida(empresa_id,conversa_id,pergunta,motivo) values (%s,%s,'?','sem dado')", (eid, cv))
    cx.execute("insert into imob.evento_entrada(empresa_id,canal,chave,corpo) values (%s,'site','e1','{}')", (eid,))
    cx.execute("insert into imob.canal_config(empresa_id,canal,identificador) values (%s,'site',%s)", (eid, f"widget-{slug}"))
    cx.execute("insert into imob.disponibilidade(empresa_id,corretor_id,dia_semana,inicio,fim) values (%s,%s,1,'09:00','18:00')", (eid, co))
    cx.execute("""insert into imob.visita(empresa_id,lead_id,imovel_id,corretor_id,inicio,fim)
                  values (%s,%s,%s,%s, now() + interval '1 day', now() + interval '1 day 1 hour')""", (eid, ld, im, co))
    cx.execute("insert into imob.achado_auditoria(empresa_id,dia,regra,gravidade,referencia,evidencia) values (%s,current_date,'t','baixa','x','semente')", (eid,))


def apagar_empresa(cx: psycopg.Connection, eid: uuid.UUID) -> None:
    for t in reversed(TABELAS_EMPRESA):
        cx.execute(f"delete from imob.{t} where empresa_id = %s", (eid,))
    cx.execute("delete from imob.empresa where id = %s", (eid,))


@pytest.fixture(scope="session")
def duas_empresas():
    sufixo = uuid.uuid4().hex[:8]
    with super_cx() as cx:
        a = semear_empresa(cx, f"ta-{sufixo}")
        b = semear_empresa(cx, f"tb-{sufixo}")
    yield a, b
    with super_cx() as cx:
        apagar_empresa(cx, a)
        apagar_empresa(cx, b)


@pytest.fixture
def app_cx():
    """Conexão como imob_app (papel da aplicação), autocommit desligado."""
    with psycopg.connect(dsn("app"), row_factory=dict_row) as cx:
        yield cx


@pytest.fixture(scope="session", autouse=True)
def _fechar_pools_no_fim():
    yield
    from modulos.nucleo import db
    db.fechar_pools()


# ---------------------------------------------------------------- guarda de rede (C3.01)
# IMOB_SEM_REDE=1: qualquer conexão a endereço que não seja loopback falha e fica registrada.
TENTATIVAS_REDE: list[str] = []
if os.environ.get("IMOB_SEM_REDE") == "1":
    _connect_original = socket.socket.connect

    def _connect_guardado(self, endereco):
        host = endereco[0] if isinstance(endereco, tuple) else str(endereco)
        try:
            local = self.family == socket.AF_UNIX or ipaddress.ip_address(host).is_loopback
        except ValueError:
            local = host == "localhost"
        if not local:
            TENTATIVAS_REDE.append(str(endereco))
            raise ConnectionRefusedError(f"rede externa bloqueada em teste: {endereco}")
        return _connect_original(self, endereco)

    socket.socket.connect = _connect_guardado


def pytest_sessionfinish(session, exitstatus):
    if os.environ.get("IMOB_SEM_REDE") == "1":
        arq = os.environ.get("IMOB_SEM_REDE_RELATORIO")
        if arq:
            with open(arq, "w") as f:
                f.write("\n".join(TENTATIVAS_REDE))
