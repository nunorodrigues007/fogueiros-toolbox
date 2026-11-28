# Fogueiro's Toolbox — Regras dos indicadores

**Versão: v0.2. Os pontos #1 a #5 seguem o original; #6 e #7 e os agregados de #1 e #2 são reconstruídos.** Fonte: posts do Fogueiro no fórum Caldeirão de Bolsa (Jornal de Negócios), tópico 57237, 2007–2008. Estas regras foram reconstruídas sem acesso às páginas originais de geotime.no.sapo.pt. Onde a regra original for diferente, prevalece o original: corrige-se aqui e no bloco `PARAMETROS` do `compute.py`, e sobe-se a versão.

Os dados usados são sempre os fechos da última sessão fechada. O texto das notas só descreve números calculados e nunca altera um estado.

| # | Indicador | Dados | Regra | Estado |
|---|---|---|---|---|
| 1 | **Médio Prazo** ✅ original | Fecho diário de S&P 500 (`SP:SPX`), NYSE Composite (`NYSE:NYA`), Nasdaq Composite (`NASDAQ:IXIC`), S&P 600 (`SP:SP600`) e NYSE Arca Tech 100 (`ICE:PSE`)\*, 120 sessões | Código ProRealTime (e-finance, 18/4/2014, "de acordo com o site geotime"): o índice fica **+1** se o fecho > MM25 **e** > MM50; fica **−1** se o fecho < MM25 **e** < MM50; entre as duas médias **mantém o valor anterior** | POSITIVO se ≥ 3/5 índices +1; senão NEGATIVO *(o agregado é reconstruído)* |
| 2 | **Longo Prazo** ✅ original | Fecho **semanal** de S&P 500 e Arca Tech 100\*, 60 semanas | Código ProRealTime: o índice fica **−1** se a semana anterior **e** a actual fecharem abaixo da MM20 **e** da MM39; senão **+1** | 2/2 POSITIVO · 1/2 NEUTRO · 0/2 NEGATIVO *(o agregado é reconstruído)* |
| 3 | **Indicador 2"** ✅ original | Novos mínimos de 52 semanas na NYSE (`INDEX:MALN`), 60 sessões | Fogueiro, 2007: *"Passa a negativo com mais dois dias acima de 40. Inverte ao fim de 4-5 dias consecutivos."* Passa a NEGATIVO com 2 sessões seguidas > 40 e a POSITIVO com 5 sessões seguidas < 40 | Nos restantes casos **mantém o estado anterior** |
| 4 | **Ajuste Fino** ✅ original | Indicador 2" + MM25 dos 5 índices do #1 | Fogueiro, 12/9/2007: *"se houver só 3 dias abaixo de 40 mas 3 das 5 MM25 estiverem já inclinadas para cima… podemos iniciar a compra"*. A MM25 está a subir se MM25(hoje) > MM25(sessão anterior) | ACTIVO se o 2" ainda não está POSITIVO, há ≥ 3 sessões seguidas < 40 **e** ≥ 3/5 MM25 a subir |
| 5 | **Volume Blast-Off** ✅ original | NYSE Up Volume / Down Volume (`USI:UVOL` / `USI:DVOL`) | Fogueiro (Set. 2007), citando Mike Cintolo (Cabot): *"two 9-to-1 volume up days … within a one-month span"*. Um dia 9:1 é um dia com rácio Up Volume/Down Volume ≥ 9 | ACTIVO se houver ≥ 2 dias 9:1 nas últimas 21 sessões; senão INACTIVO |
| 6 | **Yield Curve** | Yields dos Treasuries 1M, 3M, 6M, 1Y, 2Y, 5Y, 10Y e 30Y (`TVC:US01MY` … `TVC:US30Y`) | Spread = 10Y − 3M | INVERTIDA se spread < 0; senão NORMAL |
| 7 | **Destaques** | FTSE 100 (`TVC:UKX`), DAX (`XETR:DAX`), FXI (`AMEX:FXI`), Ouro (`TVC:GOLD`), WTI (`TVC:USOIL`) e DXY (`TVC:DXY`) | Positivo se o fecho > MM50 diária | Por mercado |

\* O original usava o **ML Technology 100**, um índice que já não é publicado. Foi substituído pelo NYSE Arca Tech 100 (`ICE:PSE`), também com 100 tecnológicas. O ML Tech 100 tinha ponderação igual e o Arca Tech 100 é ponderado pelo preço, por isso não são idênticos.

## Pontos a validar contra o original
- A regra do agregado do Médio Prazo (aqui ≥ 3/5) e do Longo Prazo com 1/2 positivo
- O índice ML Technology 100 foi substituído pelo NYSE Arca Tech 100
- Indicador 2": se "mais dois dias acima de 40" quer dizer dois dias seguidos (assim implementado) ou não; usam-se 5 sessões, o limite superior de "4-5 dias"
- Ajuste Fino: a janela usada para medir a inclinação da MM25 (aqui 1 sessão)
- Yield Curve: a regra original de leitura
- A lista original dos mercados em destaque
