# Fogueiro's Toolbox — Actualização diária (runbook)

Este processo pode ser executado por qualquer agente com acesso ao MCP do TradingView e ao repositório, ou feito à mão a partir do TradingView. As regras estão em `RULES.md`. O cálculo é feito só pelo `compute.py`.

**Quando:** dias úteis, depois do fecho de Wall Street (a partir das 21h30 de Lisboa).

## 1. Recolher os dados (TradingView `get_ohlcv`, `format="columns"`)

| Bloco | Símbolos | interval | count |
|---|---|---|---|
| Índices MP | `SP:SPX`, `NYSE:NYA`, `NASDAQ:IXIC`, `SP:SP600`, `ICE:PSE` | 1D | 120 |
| Destaques | `TVC:UKX`, `XETR:DAX`, `AMEX:FXI`, `TVC:GOLD`, `TVC:USOIL`, `TVC:DXY` | 1D | 55 |
| Amplitude | `INDEX:MALN` | 1D | 60 |
| Volume | `USI:UVOL`, `USI:DVOL` | 1D | 63 |
| Semanal | `SP:SPX`, `ICE:PSE` | 1W | 60 |
| Yields | `TVC:US01MY`, `TVC:US03MY`, `TVC:US06MY`, `TVC:US01Y`, `TVC:US02Y`, `TVC:US05Y`, `TVC:US10Y`, `TVC:US30Y` | `get_symbol_data_batch`, coluna `close` | — |

## 2. Gravar `raw/AAAA-MM-DD.json` (AAAA-MM-DD = data da sessão)
Para cada símbolo grava-se só o array `c` (fechos, pela ordem devolvida) e o `last_t` (último elemento de `t`). Os valores copiam-se tal como vêm, sem arredondar. Usa-se a mesma estrutura de `raw/2026-11-27.json`:
```json
{"as_of":"AAAA-MM-DD","source":"TradingView MCP (get_ohlcv)",
 "daily":{"SP:SPX":{"last_t":...,"c":[...]}, ...},
 "weekly":{"SP:SPX":{...},"ICE:PSE":{...}},
 "yields":{"1M":..,"3M":..,"6M":..,"1Y":..,"2Y":..,"5Y":..,"10Y":..,"30Y":..}}
```
Se a última sessão já tem raw no repositório (feriado nos EUA, por exemplo), pára-se aqui e não se faz commit.

## 3. Calcular
```
python3 compute.py raw/AAAA-MM-DD.json
```
Lê-se o output: os estados e os `avisos`. Se houver aviso de datas desalinhadas, volta-se a buscar o símbolo atrasado.

## 4. Notas (`notas/AAAA-MM-DD.json`)
Uma frase curta por bloco (chaves `mp`, `lp`, `dois_segundos`, `ajuste_fino`, `volume_blastoff`, `yield_curve`, `destaques`). As notas só descrevem os números que estão no `data.json`: valores, distância às médias e contagens. Não fazem previsões nem contradizem o estado. Depois corre-se:
```
python3 compute.py raw/AAAA-MM-DD.json --notas notas/AAAA-MM-DD.json
```

## 5. Publicar
Faz-se commit de `raw/…`, `notas/…` e `data.json` no ramo `main`, com a mensagem `dados AAAA-MM-DD`. O GitHub Pages actualiza o site sozinho.

## Execução manual (sem IA)
Copiam-se os fechos do TradingView para o raw (o export CSV do gráfico serve), escrevem-se as notas, ou deixam-se vazias, e correm-se os passos 3 a 5.
