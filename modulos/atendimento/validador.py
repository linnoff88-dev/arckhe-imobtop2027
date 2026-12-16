"""Validador anti-invenção (C5.01). Lista branca: tudo o que a resposta afirma em número, código, data,
hora, link, telefone ou disponibilidade precisa ter vindo de uma ferramenta NESTE turno.

Como confere (a revisão T1.13 trocou a lista negra de formatos por esta):
1. Os trechos reconhecidos saem do texto em ordem (link → telefone → código → dinheiro → data/hora), e
   cada um é conferido contra os fatos.
2. Preço é conferido pelo PAR: na frase que cita um código, o valor tem de ser um preço DAQUELE imóvel.
   Sem código na frase, vale o preço de qualquer imóvel consultado ou o teto que o cliente informou.
3. Data e hora na mesma frase são conferidas juntas (a hora com a data que vem antes dela).
4. Sobrou algum número no texto? Ele tem de aparecer nos fatos (quartos, área, título…) ou ser pequeno
   (até 10, como "3 opções"). Assim um formato que ninguém previu também é barrado.
Não bateu → a resposta é descartada (o orquestrador registra a dúvida e passa a humano)."""
from __future__ import annotations

import datetime as dt
import re
import unicodedata
from zoneinfo import ZoneInfo
from decimal import Decimal, InvalidOperation

NUM = r"\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d+(?:,\d{1,2})?"
MULT = r"mil\b|milh[ãa]o\b|milh[õo]es\b"
RE_URL = re.compile(r"https?://[^\s)>\]]+|www\.[^\s)>\]]+"
                    r"|\b[\w-]+(?:\.[\w-]+)*\.(?:com|net|org|imb|br)(?:\.br)?(?:/[^\s)>\]]*)?", re.I)
RE_TELEFONE = re.compile(r"\+?\(?\d[\d\s().-]{6,}\d")
RE_DINHEIRO = re.compile(
    rf"R\$\s*({NUM})(?:\s*({MULT}))?"                       # R$ 520.000 · R$ 520 mil
    rf"|({NUM})\s*({MULT})(?:\s*(?:de\s+)?reais)?"            # 520 mil · 1,2 milhão de reais
    rf"|({NUM})\s*reais\b", re.I)                             # 480.000 reais
RE_CODIGO = re.compile(r"\b[A-Za-z]{1,4}-\d{1,6}\b")
MESES = {m: i for i, m in enumerate(("janeiro", "fevereiro", "marco", "abril", "maio", "junho", "julho", "agosto",
                                     "setembro", "outubro", "novembro", "dezembro"), 1)}
RE_DATA = re.compile(r"\b(\d{1,2})/(\d{1,2})(?:/\d{2,4})?\b"
                     r"|\b(\d{1,2})\s+de\s+(" + "|".join(MESES) + r")\b"
                     r"|\bdia\s+(\d{1,2})\b(?![/\d])", re.I)
EXTENSO = {"uma": 1, "duas": 2, "tres": 3, "quatro": 4, "cinco": 5, "seis": 6, "sete": 7, "oito": 8, "nove": 9,
           "dez": 10, "onze": 11, "doze": 12, "treze": 13, "catorze": 14, "quatorze": 14, "quinze": 15,
           "dezesseis": 16, "dezessete": 17, "dezoito": 18, "dezenove": 19, "vinte": 20}
_EXT = "|".join(EXTENSO)
RE_HORA = re.compile(
    r"\b([01]?\d|2[0-3]):([0-5]\d)\b"                                    # 10:00
    r"|\b([01]?\d|2[0-3])\s*h(?:oras?|rs?)?(?:\s*e?\s*([0-5]\d))?\b"     # 10h · 10h30 · 14 h · 10 horas
    r"|\bas\s+([01]?\d|2[0-3])\b(?![/:\d])"                               # às 10
    r"|\b(?:as\s+)?(" + _EXT + r")(?:\s+e\s+meia)?\s+horas?\b"          # dez horas
    r"|\bas\s+(" + _EXT + r")\b"                                          # às dez
    r"|\b(meio-dia|meio dia)\b"
    r"|\b(\d{1,2})\s+(?:da|de)\s+(manha|tarde|noite)\b", re.I)               # 9 da manhã
RE_PERIODO = re.compile(r"\b(?:as\s+)?(\d{1,2})\s+(?:da|de)\s+(manha|tarde|noite)\b", re.I)
RE_DISPONIVEL = re.compile(r"\bdispon[ií]ve(?:l|is)\b|\blivres?\b|\bvagos?\b|\bainda\s+(?:est[aá]|tem|h[aá])\b", re.I)
RE_NEGA = re.compile(r"\b(n[ãa]o|nenhum[a]?|sem|nada)\b", re.I)
RE_NUMERO = re.compile(NUM)
RE_RELATIVO = re.compile(r"\b(hoje|amanha|depois de amanha|segunda|terca|quarta|quinta|sexta|sabado|domingo)\b", re.I)
DIA_SEMANA = {"segunda": 0, "terca": 1, "quarta": 2, "quinta": 3, "sexta": 4, "sabado": 5, "domingo": 6}
_CENTENAS = ("cem|cento|duzentos|trezentos|quatrocentos|quinhentos|seiscentos|setecentos|oitocentos|novecentos|"
             "dez|vinte|trinta|quarenta|cinquenta|sessenta|setenta|oitenta|noventa|um|dois|tres|quatro|cinco|seis|"
             "sete|oito|nove|meio")
RE_VALOR_EXTENSO = re.compile(rf"\b(?:{_CENTENAS})\b(?:\s+e\s+\w+)*\s+(?:mil\b|milh)(?!\w*\s+(?:de\s+)?(?:m2|m²|metros))", re.I)


def _sem_acento(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def _valor(num: str, mult: str | None = None) -> Decimal | None:
    s = num.strip()
    try:
        if "," in s:
            v = Decimal(s.replace(".", "").replace(",", "."))
        elif "." in s and all(len(p) == 3 for p in s.split(".")[1:]):
            v = Decimal(s.replace(".", ""))
        else:
            v = Decimal(s)
    except InvalidOperation:
        return None
    m = _sem_acento((mult or "").lower())
    if m.startswith("milh"):
        v *= 1_000_000
    elif m.startswith("mil"):
        v *= 1000
    return v.normalize()


def valores_citados(texto: str) -> set[Decimal]:
    out = set()
    for m in RE_DINHEIRO.finditer(texto):
        v = _valor(m.group(1) or m.group(3) or m.group(5), m.group(2) or m.group(4))
        if v is not None:
            out.add(v)
    return out


def _frases(texto: str) -> list[str]:
    t = re.sub(r"\bc[óo]d\.", "cód", texto)                 # "cód. AP-1" não quebra a frase
    return [f for f in re.split(r"\n+|(?<=[.!?;])\s+(?=[A-ZÀ-Úa-zà-ú•\-])", t) if f.strip()]


def _numeros_dos_fatos(fatos) -> set[Decimal]:
    """Todo número que aparece em qualquer campo de fato (preço, quartos, área, título, bairro, link…)."""
    out: set[Decimal] = set()

    def anda(x):
        if isinstance(x, dict):
            for v in x.values():
                anda(v)
        elif isinstance(x, (list, set, tuple)):
            for v in x:
                anda(v)
        elif x is not None:
            for n in RE_NUMERO.findall(str(x)):
                v = _valor(n)
                if v is not None:
                    out.add(v)
            try:
                out.add(Decimal(str(x)).normalize())
            except InvalidOperation:
                pass
    anda(fatos)
    return out


def _precos(x: dict) -> set[Decimal]:
    return {Decimal(str(x[k])).normalize() for k in ("preco_venda", "preco_aluguel", "condominio", "iptu")
            if x.get(k) not in (None, "")}


def _horas(frase: str) -> list:
    """(posição, hora, minuto, trecho) de cada horário citado."""
    out = []
    for m in RE_PERIODO.finditer(frase):  # "às 3 da tarde" antes de "às 3", senão vira 03:00
        h = int(m.group(1))
        if m.group(2).lower() in ("tarde", "noite") and h < 12:
            h += 12
        out.append((m.start(), h, 0, m.span()))
    usados = [x[3] for x in out]
    for m in RE_HORA.finditer(frase):
        if any(a <= m.start() < b for a, b in usados):
            continue
        g = m.groups()
        if g[0] is not None:
            h, mi = int(g[0]), int(g[1])
        elif g[2] is not None:
            h, mi = int(g[2]), int(g[3] or 0)
        elif g[4] is not None:
            h, mi = int(g[4]), 0
        elif g[5] is not None:
            h, mi = EXTENSO[g[5].lower()], (30 if "meia" in m.group(0).lower() else 0)
        elif g[6] is not None:
            h, mi = EXTENSO[g[6].lower()], 0
        elif g[7] is not None:
            h, mi = 12, 0
        else:
            h, mi = int(g[8]), 0
            if g[9].lower() in ("tarde", "noite") and h < 12:
                h += 12
        out.append((m.start(), h, mi, m.span()))
    return out


def _datas(frase: str, dias_fonte: set, hoje: dt.date) -> list:
    """(posição, rótulo, datas possíveis, relativa?, trecho). As datas possíveis já vêm cruzadas com a fonte."""
    out = []
    for m in RE_DATA.finditer(frase):
        g = m.groups()
        if g[0] is not None:
            d, mes, rot = int(g[0]), int(g[1]), f"{g[0]}/{g[1]}"
        elif g[2] is not None:
            d, mes, rot = int(g[2]), MESES[g[3].lower()], f"{g[2]} de {g[3]}"
        else:
            d, mes, rot = int(g[4]), None, f"dia {g[4]}"
        cand = {x for x in dias_fonte if x.day == d and (mes is None or x.month == mes)}
        out.append((m.start(), rot, cand, False, m.span()))
    for m in RE_RELATIVO.finditer(frase):
        w = m.group(1).lower()
        if w in DIA_SEMANA:
            cand = {x for x in dias_fonte if x.weekday() == DIA_SEMANA[w]}
        else:
            alvo = hoje + dt.timedelta(days={"hoje": 0, "amanha": 1}.get(w, 2))
            cand = {x for x in dias_fonte if x == alvo}
        out.append((m.start(), w, cand, True, m.span()))
    return out


LIGA_DEPOIS = re.compile(r"^\s*,?\s*(?:d[oae]|n[oa]|em|para|pra)?\s*(?:dia\s*)?$", re.I)   # "15:00 do dia 16/12"
LIGA_ANTES = re.compile(r"^\s*,?\s*(?:as|a partir das|por volta das)?\s*$", re.I)           # "16/12 às 15:00"


def _data_da_hora(texto: str, datas: list, pos: int):
    """A data a que a hora se refere: a ligada por preposição logo depois, senão a logo antes, senão a mais perto."""
    fim_hora = next((m.end() for m in RE_HORA.finditer(texto) if m.start() == pos), pos)
    depois = [d for d in datas if d[4][0] >= fim_hora]
    antes = [d for d in datas if d[4][1] <= pos]
    if depois:
        d = min(depois, key=lambda x: x[4][0])
        if LIGA_DEPOIS.match(texto[fim_hora:d[4][0]]):
            return d
    if antes:
        d = max(antes, key=lambda x: x[4][1])
        if LIGA_ANTES.match(texto[d[4][1]:pos]):
            return d
    return min(datas, key=lambda x: min(abs(x[4][0] - pos), abs(x[4][1] - pos)))


def _apaga(texto: str, spans) -> str:
    for a, b in sorted(spans, reverse=True):
        texto = texto[:a] + " " * (b - a) + texto[b:]
    return texto


def validar(texto: str, fatos: dict, codigos_empresa: set[str], proibidos: list[str] | None = None,
            hoje: dt.date | None = None) -> list[str]:
    """Devolve a lista de problemas (vazia = aprovada). `proibidos`: trechos que nunca saem (ex.: as instruções)."""
    probs: list[str] = []

    def p(msg: str):
        if msg not in probs:
            probs.append(msg)

    baixo = " ".join(texto.lower().split())
    for trecho in proibidos or []:
        t = " ".join(trecho.lower().split())
        if len(t) >= 25 and t in baixo:
            p("vazamento das instruções")
            break

    hoje = hoje or dt.datetime.now(ZoneInfo("America/Sao_Paulo")).date()
    imoveis = {str(k).upper(): v for k, v in (fatos.get("imoveis") or {}).items()}
    precos_por_cod = {k: _precos(v) for k, v in imoveis.items()}
    todos_precos = set().union(*precos_por_cod.values()) if precos_por_cod else set()
    teto_cliente = set()
    if (fatos.get("necessidade") or {}).get("preco_max") not in (None, ""):
        teto_cliente.add(Decimal(str(fatos["necessidade"]["preco_max"])).normalize())
    horarios = set(fatos.get("horarios") or set())
    if fatos.get("visita"):
        horarios.add(fatos["visita"]["inicio"])
    pares_ok = {(dt.date.fromisoformat(h[:10]), int(h[11:13]), int(h[14:16])) for h in horarios}
    horas_ok = {(hh, mi) for _, hh, mi in pares_ok}
    dias_fonte = {d for d, _, _ in pares_ok}
    urls_ok = {re.sub(r"^https?://", "", str(x.get(k))).rstrip("/").lower()
               for x in imoveis.values() for k in ("url", "foto") if x.get(k)}
    numeros_ok = _numeros_dos_fatos(fatos.get("imoveis") or {})
    cods_empresa = {c.upper() for c in codigos_empresa}
    ultimo_cod = None  # o preço vale para o último imóvel citado, mesmo que em frase anterior

    for frase in _frases(texto):
        resto = _sem_acento(frase)

        spans = []
        for m in RE_URL.finditer(resto):
            u = m.group(0).rstrip(".,;")
            if re.sub(r"^https?://", "", u).rstrip("/").lower() not in urls_ok:
                p(f"link sem fonte: {u}")
            spans.append(m.span())
        resto = _apaga(resto, spans)

        spans = []
        for m in RE_TELEFONE.finditer(resto):
            if len(re.sub(r"\D", "", m.group(0))) >= 8 and not re.fullmatch(NUM, m.group(0).strip()):
                p("número de telefone na resposta")
                spans.append(m.span())
        resto = _apaga(resto, spans)

        cods = [(m.start(), m.group(0).upper(), m.span()) for m in RE_CODIGO.finditer(resto)]
        for c in cods_empresa:
            cods += [(m.start(), c, m.span()) for m in re.finditer(rf"(?<![\w-]){re.escape(c)}(?![\w-])", resto, re.I)]
        cods.sort()
        for _, c, _ in cods:
            if c not in imoveis:
                p(f"imóvel citado sem fonte no turno: {c}")
        resto = _apaga(resto, [x[2] for x in cods])

        spans = []
        for m in RE_DINHEIRO.finditer(resto):
            spans.append(m.span())
            v = _valor(m.group(1) or m.group(3) or m.group(5), m.group(2) or m.group(4))
            if v is None:
                continue
            antes = [c for pos, c, _ in cods if pos < m.start()]
            cod = antes[-1] if antes else ultimo_cod
            if cod is not None and cod in imoveis:
                ok = v in precos_por_cod[cod]
            elif cod is not None:
                ok = False  # código sem fonte: o preço dele também não tem
            else:
                ok = v in todos_precos or v in teto_cliente
            if not ok:
                p(f"valor sem fonte: {v}" + (f" para {cod}" if cod else ""))
        distintos = {c for _, c, _ in cods}
        ultimo_cod = cods[-1][1] if len(distintos) == 1 else None  # vários imóveis na frase: não herda
        resto = _apaga(resto, spans)
        if RE_VALOR_EXTENSO.search(resto):
            p("valor por extenso (use o número que veio do cadastro)")

        datas, horas = _datas(resto, dias_fonte, hoje), _horas(resto)
        for _, rot, cand, relativa, _ in datas:
            if not relativa and not cand:
                p(f"data sem fonte: {rot}")
        for pos, hh, mi, _ in horas:
            if datas:
                _, rot, cand, _, _ = _data_da_hora(resto, datas, pos)
                if not any((d, hh, mi) in pares_ok for d in cand):
                    p(f"horário sem fonte: {rot} {hh:02d}:{mi:02d}")
            elif (hh, mi) not in horas_ok:
                p(f"horário sem fonte: {hh:02d}:{mi:02d}")
        resto = _apaga(resto, [x[4] for x in datas] + [x[3] for x in horas])

        for n in RE_NUMERO.findall(resto):
            v = _valor(n)
            if v is not None and v > 10 and v not in numeros_ok and v not in teto_cliente:
                p(f"número sem fonte: {n}")

        for clausula in re.split(r"[,;:!?]|\.(?!\d)", frase):
            m = RE_DISPONIVEL.search(clausula)
            if m and not RE_NEGA.search(clausula[:m.start()]) and not imoveis and not horarios:
                p("afirma disponibilidade sem consulta no turno")
    return probs
