#!/usr/bin/env python3
"""
Fogueiro's Toolbox — cálculo determinístico dos indicadores.

Uso:
    python3 compute.py raw/AAAA-MM-DD.json            # escreve data.json
    python3 compute.py raw/AAAA-MM-DD.json --notas notas.json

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
MM_CURTA, MM_LONGA = 25, 50          # Médio Prazo: fecho > MM25 e fecho > MM50
MP_MIN_POSITIVOS = 3                 # ≥3 de 5 → POSITIVO

LP_INDICES = [("SP:SPX", "S&P 500"), ("ICE:PSE", "NYSE Arca Tech 100")]
LP_MM_SEMANAL = 30                   # Longo Prazo: fecho semanal > MM30 semanal

DOIS_SEG_LIMITE = 40                 # Indicador 2": new lows NYSE < 40 → POSITIVO

AF_LOOKBACK = 1                      # Ajuste Fino: MM25(hoje) > MM25(hoje-1) → a subir
AF_MIN_SUBIR = 3                     # ≥3 de 5 MM25 a subir → POSITIVO

VBO_LIMIAR = 9.0                     # dia 9:1 = UVOL/DVOL ≥ 9
VBO_JANELA_MES = 21                  # "último mês" = 21 sessões
VBO_JANELA_SINAL = 63                # sinal activo: ≥2 dias 9:1 em 63 sessões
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


def d(ts):
    return datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).strftime("%Y-%m-%d")


def main():
    raw = json.load(open(sys.argv[1]))
    notas = {}
    if "--notas" in sys.argv:
        notas = json.load(open(sys.argv[sys.argv.index("--notas") + 1]))
    D, W = raw["daily"], raw["weekly"]
    avisos = []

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
        m25, m50 = sma(c, MM_CURTA), sma(c, MM_LONGA)
        pos = f > m25 and f > m50
        mp.append({"name": nome, "pos": pos, "close": round(f, 2),
                   "mm25": round(m25, 2), "mm50": round(m50, 2),
                   "mm": f"{'>' if f > m25 else '<'} MM25 · {'>' if f > m50 else '<'} MM50"})
    n_pos = sum(i["pos"] for i in mp)
    mp_status = "POSITIVO" if n_pos >= MP_MIN_POSITIVOS else "NEGATIVO"

    # ── Longo Prazo
    lp = []
    for s, nome in LP_INDICES:
        c = W[s]["c"]; f = c[-1]; m = sma(c, LP_MM_SEMANAL)
        lp.append({"name": nome, "pos": f > m, "close": round(f, 2), "mm30w": round(m, 2),
                   "mm": f"{'Acima' if f > m else 'Abaixo'} MM{LP_MM_SEMANAL} sem."})
    n_lp = sum(i["pos"] for i in lp)
    lp_status = "POSITIVO" if n_lp == len(lp) else "NEGATIVO" if n_lp == 0 else "NEUTRO"

    # ── Indicador 2 segundos
    nl = D["INDEX:MALN"]["c"][-1]
    dois_status = "POSITIVO" if nl < DOIS_SEG_LIMITE else "NEGATIVO"

    # ── Ajuste Fino
    af = []
    for s, nome in MP_INDICES:
        c = D[s]["c"]
        hoje, antes = sma(c, MM_CURTA), sma(c, MM_CURTA, AF_LOOKBACK)
        af.append({"name": nome, "up": hoje > antes, "delta": round(hoje - antes, 2)})
    n_up = sum(i["up"] for i in af)
    af_status = "POSITIVO" if n_up >= AF_MIN_SUBIR else "NEGATIVO"

    # ── Volume Blast-Off
    up, dn = D["USI:UVOL"]["c"], D["USI:DVOL"]["c"]
    n = min(len(up), len(dn))
    ratios = [u / v if v else float("inf") for u, v in zip(up[-n:], dn[-n:])]
    dias_mes = sum(r >= VBO_LIMIAR for r in ratios[-VBO_JANELA_MES:])
    dias_sinal = sum(r >= VBO_LIMIAR for r in ratios[-VBO_JANELA_SINAL:])
    if n < VBO_JANELA_SINAL:
        avisos.append(f"Volume: só {n} sessões, janela do sinal pede {VBO_JANELA_SINAL}")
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
        "versao_regras": "v0-provisoria",
        "sessao": sessao,
        "gerado_em": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
        "fonte": raw.get("source", ""),
        "avisos": avisos,
        "mp": {"indices": mp, "positivos": n_pos, "status": mp_status, "nota": notas.get("mp", "")},
        "lp": {"indices": lp, "positivos": n_lp, "status": lp_status, "nota": notas.get("lp", "")},
        "dois_segundos": {"new_lows": nl, "limite": DOIS_SEG_LIMITE, "status": dois_status,
                          "nota": notas.get("dois_segundos", "")},
        "ajuste_fino": {"indices": af, "a_subir": n_up, "status": af_status,
                        "nota": notas.get("ajuste_fino", "")},
        "volume_blastoff": {"ratio_hoje": round(ratios[-1], 2), "dias_9_1_mes": dias_mes,
                            "dias_9_1_63s": dias_sinal, "signal_activo": vbo_sinal,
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
    print("sessao:", sessao, "| avisos:", avisos or "nenhum")


if __name__ == "__main__":
    main()
