# ESTRATEGIAS PINE SCRIPT PARA TRADINGVIEW
> Código listo para copiar y pegar en TradingView Pine Editor
> Requiere: Iniciar sesión en TradingView (tú debes hacerlo manualmente)
> Costo: $0 - Código gratuito

---

## ESTRATEGIA 1: RSI + MEDIAS MÓVILES (Backtest automático)

```pinescript
//@version=5
strategy("RSI + MA Strategy", overlay=true, initial_capital=1000, default_qty_type=strategy.percent_of_equity, default_qty_value=10)

// Inputs
rsiLength = input.int(14, "RSI Length")
rsiOversold = input.int(30, "RSI Oversold")
rsiOverbought = input.int(70, "RSI Overbought")
maFast = input.int(9, "MA Fast")
maSlow = input.int(21, "MA Slow")
stopLossPct = input.float(2.0, "Stop Loss %") / 100
takeProfitPct = input.float(4.0, "Take Profit %") / 100

// Indicadores
rsi = ta.rsi(close, rsiLength)
maF = ta.sma(close, maFast)
maS = ta.sma(close, maSlow)

// Condiciones de entrada
longCondition = rsi < rsiOversold and close > maS and maF > maS
shortCondition = rsi > rsiOverbought and close < maS and maF < maS

// Ejecución
if (longCondition)
    strategy.entry("Long", strategy.long)
if (shortCondition)
    strategy.entry("Short", strategy.short)

// Stop loss y Take Profit
if (strategy.position_size > 0)
    strategy.exit("Exit Long", "Long", stop=close*(1-stopLossPct), limit=close*(1+takeProfitPct))
if (strategy.position_size < 0)
    strategy.exit("Exit Short", "Short", stop=close*(1+stopLossPct), limit=close*(1-takeProfitPct))

// Visualización
plot(maF, color=color.blue, title="MA Fast")
plot(maS, color=color.orange, title="MA Slow")
bgcolor(longCondition ? color.green : shortCondition ? color.red : na, transp=90)
```

---

## ESTRATEGIA 2: MACD + BOLLINGER BANDS

```pinescript
//@version=5
strategy("MACD + Bollinger Bands", overlay=true, initial_capital=1000, default_qty_type=strategy.percent_of_equity, default_qty_value=10)

// Inputs
bbLength = input.int(20, "BB Length")
bbMult = input.float(2.0, "BB Mult")
macdFast = input.int(12, "MACD Fast")
macdSlow = input.int(26, "MACD Slow")
macdSignal = input.int(9, "MACD Signal")

// Bollinger Bands
[basis, upper, lower] = ta.bb(close, bbLength, bbMult)

// MACD
[macdLine, signalLine, histLine] = ta.macd(close, macdFast, macdSlow, macdSignal)

// Condiciones
longCondition = close < lower and macdLine > signalLine
shortCondition = close > upper and macdLine < signalLine

// Ejecución
if (longCondition)
    strategy.entry("Long", strategy.long)
if (shortCondition)
    strategy.entry("Short", strategy.short)

// Salida por reversión
if (strategy.position_size > 0 and close > basis)
    strategy.close("Long")
if (strategy.position_size < 0 and close < basis)
    strategy.close("Short")

// Visualización
plot(upper, color=color.gray, title="BB Upper")
plot(lower, color=color.gray, title="BB Lower")
plot(basis, color=color.purple, title="BB Basis")
bgcolor(longCondition ? color.green : shortCondition ? color.red : na, transp=90)
```

---

## ESTRATEGIA 3: EMA CROSS + VOLUMEN

```pinescript
//@version=5
strategy("EMA Cross + Volume", overlay=true, initial_capital=1000, default_qty_type=strategy.percent_of_equity, default_qty_value=10)

// Inputs
emaFastLen = input.int(9, "EMA Fast")
emaSlowLen = input.int(21, "EMA Slow")
volMult = input.float(1.5, "Volume Multiplier")

// EMAs
emaF = ta.ema(close, emaFastLen)
emaS = ta.ema(close, emaSlowLen)

// Volumen
volAvg = ta.sma(volume, 20)
highVolume = volume > volAvg * volMult

// Cruzamiento
crossUp = ta.crossover(emaF, emaS)
crossDown = ta.crossunder(emaF, emaS)

// Condiciones
longCondition = crossUp and highVolume
shortCondition = crossDown and highVolume

// Ejecución
if (longCondition)
    strategy.entry("Long", strategy.long)
if (shortCondition)
    strategy.entry("Short", strategy.short)

// Salida
if (strategy.position_size > 0 and crossDown)
    strategy.close("Long")
if (strategy.position_size < 0 and crossUp)
    strategy.close("Short")

// Visualización
plot(emaF, color=color.green, title="EMA Fast")
plot(emaS, color=color.red, title="EMA Slow")
bgcolor(longCondition ? color.green : shortCondition ? color.red : na, transp=90)
```

---

## ESTRATEGIA 4: SCALPING 1 MINUTO (BTC/USDT)

```pinescript//@version=5
strategy("Scalping 1m BTC", overlay=true, initial_capital=100, default_qty_type=strategy.cash, default_qty_value=10)

// Inputs
rsiLen = input.int(7, "RSI Length")
rsiBuy = input.int(35, "RSI Buy Zone")
rsiSell = input.int(65, "RSI Sell Zone")
atrLen = input.int(14, "ATR Length")
atrMult = input.float(1.5, "ATR Multiplier")

// Indicadores
rsiVal = ta.rsi(close, rsiLen)
atrVal = ta.atr(atrLen)

// Entradas
longCondition = rsiVal < rsiBuy
shortCondition = rsiVal > rsiSell

if (longCondition)
    strategy.entry("Long", strategy.long)
if (shortCondition)
    strategy.entry("Short", strategy.short)

// Salida dinámica con ATR
if (strategy.position_size > 0)
    strategy.exit("Exit Long", "Long", stop=close - atrVal * atrMult, limit=close + atrVal * atrMult * 2)
if (strategy.position_size < 0)
    strategy.exit("Exit Short", "Short", stop=close + atrVal * atrMult, limit=close - atrVal * atrMult * 2)

// Visualización
plot(rsiVal < rsiBuy ? low : na, color=color.green, style=plot.style_cross, linewidth=3)
plot(rsiVal > rsiSell ? high : na, color=color.red, style=plot.style_cross, linewidth=3)
```

---

## CÓMO USAR EN TRADINGVIEW

1. **Iniciar sesión** en TradingView (tú debes hacerlo manualmente)
2. Abrir **Pine Editor** (panel inferior)
3. **Copiar y pegar** el código de cualquier estrategia
4. Hacer clic en **"Add to Chart"**
5. Hacer clic en **"Strategy Tester"** para ver el backtest
6. Ajustar parámetros según el mercado que operes

---

## MERCADOS RECOMENDADOS PARA BACKTEST

| Mercado | Temporalidad | Capital sugerido |
|---------|-------------|------------------|
| BTCUSDT | 1m, 5m, 15m | $100 - $1,000 |
| ETHUSDT | 5m, 15m, 1h | $100 - $1,000 |
| NAS100 | 15m, 1h, 4h | $500 - $5,000 |
| XAUUSD (Oro) | 15m, 1h | $500 - $5,000 |

---

## ARCHIVOS CREADOS

- `scripts/tradingview_pinescript_strategies.md` - Este documento con 4 estrategias

**Nota:** Todo el código es gratuito y de código abierto. Tú debes ejecutar el backtest en tu cuenta de TradingView.