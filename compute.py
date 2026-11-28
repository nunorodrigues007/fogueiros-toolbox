#!/usr/bin/env python3
"""
Fogueiro's Toolbox — cálculo determinístico dos indicadores.

Uso:
    python3 compute.py raw/AAAA-MM-DD.json            # escreve data.json
    python3 compute.py raw/AAAA-MM-DD.json --notas notas.json
    python3 compute.py raw/AAAA-MM-DD.json --sem-verificacao   # só execução manual

Entrada: ficheiro raw com fechos (ver RUNBOOK.md, passo 2).
Saída:   data.json (lido pelo index.html).

As regras estão descritas em RULES.md. Os parâmetros numéricos estão
TODOS no bloco PARAMETROS abaixo — alterar uma regra = alterar aqui E em RULES.md.
Sem dependências externas (só biblioteca padrão do Python 3).
"""
import json, sys, datetime

# ───────────────────────── PARAMETROS (v0 provisória) ─────────────────────────
MP_INDICES = [("SP:SPX", "S&P 500"), ("NYSE:NYA", "NYSE Composite"),
              ("NASDAQ:IXIC", "Nasdaq Composite"), ("SP:SP600", "S&P 600 Small Caps"),
              ("ICE:PSE", "NYSE Arca Tech 100")]
MM_CURTA, MM_LONGA = 25, 50          # Médio Prazo (original, código ProRealTime 2014):
                                     #   índice +1 se fecho > MM25 e > MM50; -1 se fecho < ambas;
                                     #   entre as médias mantém o estado anterior
MP_MIN_POSITIVOS = 3                 # ≥3 de 5 → POSITIVO

LP_INDICES = [("SP:SPX", "S&P 500"), ("ICE:PSE", "NYSE Arca Tech 100")]
LP_MM_A, LP_MM_B = 20, 39            # Longo Prazo (original): semanal; NEGATIVO se as 2 últimas
                                     #   semanas fecharem abaixo da MM20 e da MM39; senão POSITIVO

DOIS_SEG_LIMITE = 40                 # Indicador 2" (original Fogueiro, 2007):
DOIS_SEG_DIAS_NEG = 2                #   passa a NEGATIVO com 2 sessões seguidas > 40
DOIS_SEG_DIAS_POS = 5                #   inverte para POSITIVO com 5 sessões seguidas < 40
                                     #   caso contrário mantém o estado anterior

AF_LOOKBACK = 1                      # MM25 a subir: MM25(hoje) > MM25(sessão anterior)
AF_MIN_SUBIR = 3                     # Ajuste Fino (original): com 2" NEGATIVO, se houver
AF_DIAS_ABAIXO = 3                   #   ≥3 sessões seguidas < 40 E ≥3/5 MM25 a subir → ACTIVO

VBO_LIMIAR = 9.0                     # dia 9:1 = UVOL/DVOL ≥ 9
VBO_JANELA_MES = 21                  # "último mês" = 21 sessões
VBO_JANELA_SINAL = 21                # original (Cabot/Fogueiro): ≥2 dias 9:1 no espaço de um mês
VBO_MIN_DIAS_SINAL = 2

YC_TENORES = ["1M", "3M", "6M", "1Y", "2Y", "5Y", "10Y", "30Y"]
# curva INVERTIDA se 10Y < 3M

DESTAQUES = [("TVC:UKX", "FTSE 100"), ("XETR:DAX", "DAX"), ("AMEX:FXI", "China (FXI)"),
             ("TVC:GOLD", "Ouro"), ("TVC:USOIL", "Petróleo WTI"), ("TVC:DXY", "Dólar (DXY)")]
DEST_MM = 50                         # destaque positivo se fecho > MM50
# ──────────────────────────────────────────────────────────────────────────────


def sma(c, n, offset=0):
    """Média simples dos n fechos terminando em len(c)-1-offset."""
    end = len(c) - offset
    if end < n:
        raise ValueError(f"série curta: precisa de {n + offset} fechos, tem {len(c)}")
    return sum(c[end - n:end]) / n


def verificar(raw):
    """Chave de segurança: compara cada série do raw com valores calculados no
    servidor do TradingView (verificar.pine): nº de fechos, data e valor do último
    fecho, e soma de todos os fechos. Devolve a lista de erros (vazia = OK)."""
    V = raw.get("verificacao")
    if not V:
        return ["raw sem bloco 'verificacao'"]
    erros = []
    series = [("D:" + s, v) for s, v in raw["daily"].items()] + \
             [("W:" + s, v) for s, v in raw["weekly"].items()]
    for k, v in series:
        ref = V.get(k)
        if ref is None:
            erros.append(f"{k}: sem verificação"); continue
        c = v["c"]
        if len(c) != ref["n"]:
            erros.append(f"{k}: {len(c)} fechos no raw, verificação feita com N={ref['n']}")
        if v["last_t"] != ref["t"]:
            erros.append(f"{k}: last_t {v['last_t']} ≠ {ref['t']}")
        if abs(c[-1] - ref["fecho"]) > 1e-9 * max(1, abs(ref["fecho"])):
            erros.append(f"{k}: último fecho {c[-1]} ≠ {ref['fecho']}")
        if abs(sum(c) - ref["soma"]) > 1e-7 * max(1, abs(ref["soma"])):
            erros.append(f"{k}: soma {sum(c):.6f} ≠ {ref['soma']} (há fechos mal copiados)")
    return erros


def d(ts):
    return datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).strftime("%Y-%m-%d")


def main():
    raw = json.load(open(sys.argv[1]))
    notas = {}
    if "--notas" in sys.argv:
        notas = json.load(open(sys.argv[sys.argv.index("--notas") + 1]))
    D, W = raw["daily"], raw["weekly"]
    avisos = []

    erros = verificar(raw)
    if erros and "--sem-verificacao" not in sys.argv:
        print("VERIFICAÇÃO FALHOU — data.json NÃO foi escrito:")
        for e in erros: print("  -", e)
        sys.exit(2)
    verificado = not erros
    if erros:
        avisos.append("Dados NÃO verificados contra o TradingView (execução manual)")

    # Verificação de datas: os índices EUA têm de terminar na mesma sessão
    us = ["SP:SPX", "NYSE:NYA", "NASDAQ:IXIC", "SP:SP600", "ICE:PSE",
          "INDEX:MALN", "USI:UVOL", "USI:DVOL"]
    datas_us = {s: d(D[s]["last_t"]) for s in us}
    if len(set(datas_us.values())) > 1:
        avisos.append("Datas desalinhadas nos dados EUA: " + json.dumps(datas_us))
    sessao = max(datas_us.values())

    # ── Médio Prazo
    mp = []
    for s, nome in MP_INDICES:
        c = D[s]["c"]; f = c[-1]
        est = None
        for k in range(MM_LONGA, len(c) + 1):
            sub = c[:k]; x = sub[-1]; a, b = sma(sub, MM_CURTA), sma(sub, MM_LONGA)
            if x > a and x > b: est = True
            elif x < a and x < b: est = False
        if est is None:
            avisos.append(f"Médio Prazo: {nome} entre médias em todo o histórico; assumido NEGATIVO")
            est = False
        m25, m50 = sma(c, MM_CURTA), sma(c, MM_LONGA)
        pos = est
        mp.append({"name": nome, "pos": pos, "close": round(f, 2),
                   "mm25": round(m25, 2), "mm50": round(m50, 2),
                   "mm": f"{'>' if f > m25 else '<'} MM25 · {'>' if f > m50 else '<'} MM50"})
    n_pos = sum(i["pos"] for i in mp)
    mp_status = "POSITIVO" if n_pos >= MP_MIN_POSITIVOS else "NEGATIVO"

    # ── Longo Prazo
    lp = []
    for s, nome in LP_INDICES:
        c = W[s]["c"]; f = c[-1]
        a0, b0 = sma(c, LP_MM_A), sma(c, LP_MM_B)
        a1, b1 = sma(c, LP_MM_A, 1), sma(c, LP_MM_B, 1)
        abaixo0 = f < a0 and f < b0
        abaixo1 = c[-2] < a1 and c[-2] < b1
        neg = abaixo0 and abaixo1
        lp.append({"name": nome, "pos": not neg, "close": round(f, 2),
                   "mm20w": round(a0, 2), "mm39w": round(b0, 2),
                   "mm": f"{'<' if f < a0 else '>'} MM20s · {'<' if f < b0 else '>'} MM39s"
                         f" · sem. anterior {'abaixo' if abaixo1 else 'não abaixo'}"})
    n_lp = sum(i["pos"] for i in lp)
    lp_status = "POSITIVO" if n_lp == len(lp) else "NEGATIVO" if n_lp == 0 else "NEUTRO"

    # ── Indicador 2 segundos
    serie = D["INDEX:MALN"]["c"]
    nl = serie[-1]
    estado, seg_abaixo, seg_acima, mudou_em = None, 0, 0, None
    for i, v in enumerate(serie):
        if v < DOIS_SEG_LIMITE:
            seg_abaixo += 1; seg_acima = 0
        elif v > DOIS_SEG_LIMITE:
            seg_acima += 1; seg_abaixo = 0
        else:                       # exactamente 40: interrompe ambas as contagens
            seg_abaixo = seg_acima = 0
        novo = estado
        if seg_abaixo >= DOIS_SEG_DIAS_POS: novo = "POSITIVO"
        if seg_acima >= DOIS_SEG_DIAS_NEG: novo = "NEGATIVO"
        if novo != estado: estado, mudou_em = novo, len(serie) - 1 - i
    if estado is None:
        estado = "INDEFINIDO"
        avisos.append("Indicador 2: histórico insuficiente para determinar o estado")
    dois_status = estado

    # ── Ajuste Fino
    af = []
    for s, nome in MP_INDICES:
        c = D[s]["c"]
        hoje, antes = sma(c, MM_CURTA), sma(c, MM_CURTA, AF_LOOKBACK)
        af.append({"name": nome, "up": hoje > antes, "delta": round(hoje - antes, 2)})
    n_up = sum(i["up"] for i in af)
    af_activo = (dois_status != "POSITIVO" and seg_abaixo >= AF_DIAS_ABAIXO
                 and n_up >= AF_MIN_SUBIR)
    af_status = "ACTIVO" if af_activo else "INACTIVO"

    # ── Volume Blast-Off
    up, dn = D["USI:UVOL"]["c"], D["USI:DVOL"]["c"]
    n = min(len(up), len(dn))
    ratios = [u / v if v else float("inf") for u, v in zip(up[-n:], dn[-n:])]
    dias_mes = sum(r >= VBO_LIMIAR for r in ratios[-VBO_JANELA_MES:])
    dias_sinal = sum(r >= VBO_LIMIAR for r in ratios[-VBO_JANELA_SINAL:])
    dias_3m = sum(r >= VBO_LIMIAR for r in ratios[-63:])
    vbo_sinal = dias_sinal >= VBO_MIN_DIAS_SINAL

    # ── Yield curve
    y = raw["yields"]
    ten = [{"tenor": t, "rate": round(y[t], 3)} for t in YC_TENORES]
    spread = y["10Y"] - y["3M"]
    invertida = spread < 0

    # ── Destaques
    dest = []
    for s, nome in DESTAQUES:
        c = D[s]["c"]; f = c[-1]; m = sma(c, DEST_MM)
        dest.append({"name": nome, "pos": f > m, "close": round(f, 3), "mm50": round(m, 3),
                     "mm": f"{'Acima' if f > m else 'Abaixo'} MM{DEST_MM}"})

    out = {
        "versao_regras": "v0.2",
        "sessao": sessao,
        "gerado_em": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
        "fonte": raw.get("source", ""),
        "avisos": avisos,
        "verificado": verificado,
        "mp": {"indices": mp, "positivos": n_pos, "status": mp_status, "nota": notas.get("mp", "")},
        "lp": {"indices": lp, "positivos": n_lp, "status": lp_status, "nota": notas.get("lp", "")},
        "dois_segundos": {"new_lows": nl, "limite": DOIS_SEG_LIMITE, "status": dois_status,
                          "sessoes_abaixo": seg_abaixo, "sessoes_acima": seg_acima,
                          "dias_pos": DOIS_SEG_DIAS_POS, "dias_neg": DOIS_SEG_DIAS_NEG,
                          "estado_ha_sessoes": mudou_em, "ultimas5": serie[-5:],
                          "nota": notas.get("dois_segundos", "")},
        "ajuste_fino": {"indices": af, "a_subir": n_up, "status": af_status,
                        "sessoes_abaixo_40": seg_abaixo,
                        "nota": notas.get("ajuste_fino", "")},
        "volume_blastoff": {"ratio_hoje": round(ratios[-1], 2), "dias_9_1_mes": dias_mes,
                            "dias_9_1_63s": dias_3m, "signal_activo": vbo_sinal,
                            "status": "ACTIVO" if vbo_sinal else "INACTIVO",
                            "nota": notas.get("volume_blastoff", "")},
        "yield_curve": {"tenores": ten, "spread_10y_3m": round(spread, 3),
                        "invertida": invertida, "status": "INVERTIDA" if invertida else "NORMAL",
                        "nota": notas.get("yield_curve", "")},
        "destaques": {"items": dest, "nota": notas.get("destaques", "")},
    }
    json.dump(out, open("data.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps({k: out[k]["status"] for k in
                      ["mp", "lp", "dois_segundos", "ajuste_fino", "volume_blastoff", "yield_curve"]},
                     ensure_ascii=False))
    print("sessao:", sessao, "| verificado:", verificado, "| avisos:", avisos or "nenhum")


if __name__ == "__main__":
    main()
