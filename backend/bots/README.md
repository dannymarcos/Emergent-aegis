# 🤖 Sistema de Trading con RL - Aegis Bots

## 📋 Descripción

Sistema de trading automatizado usando **Reinforcement Learning** con:
- ✅ **Stable-Baselines3** (PPO, A2C, DQN)
- ✅ **Entrenamiento con datos históricos** (1m, 5m, 10m, 15m, 30m, 1h, 2h, 3h, 4h)
- ✅ **Comisiones reales** de cada exchange
- ✅ **20 bots disponibles** para todos los usuarios
- ✅ **Modelos entrenados** por timeframe

---

## 🚀 Cómo Entrenar los Bots

### Opción 1: Vía API (Recomendado para Admin)

Como administrador, puedes entrenar los modelos usando el endpoint:

```bash
POST /api/aegis/train
{
  "exchange_id": "binance",
  "symbol": "BTC/USDT",
  "timeframes": ["1m", "5m", "15m", "30m", "1h", "2h", "4h"],
  "algorithm": "PPO"
}
```

**Nota:** Solo el admin puede entrenar modelos.

### Opción 2: Script de Python

Ejecuta el script de entrenamiento:

```bash
cd /app/backend
python3 train_bots.py
```

Este script:
1. Se conecta a la base de datos
2. Obtiene el admin y sus exchanges conectados
3. Descarga datos históricos de BTC/USDT
4. Entrena modelos para 9 timeframes (1m, 5m, 10m, 15m, 30m, 1h, 2h, 3h, 4h)
5. Guarda los modelos entrenados en `/app/backend/bots/trained_models/`

**Tiempo estimado:** 1-2 horas para todos los timeframes

---

## 📊 Timeframes Disponibles

Los bots se entrenan con estos timeframes:
- **1m** - 1 minuto (scalping rápido)
- **5m** - 5 minutos (scalping medio)
- **10m** - 10 minutos
- **15m** - 15 minutos
- **30m** - 30 minutos (day trading)
- **1h** - 1 hora
- **2h** - 2 horas
- **3h** - 3 horas
- **4h** - 4 horas (swing trading)

---

## 💰 Comisiones por Exchange

El sistema usa las comisiones reales de cada exchange:

| Exchange | Comisión |
|----------|----------|
| BingX    | 0.05%    |
| OKX      | 0.08%    |
| Binance  | 0.10%    |
| Bybit    | 0.10%    |
| KuCoin   | 0.10%    |
| Bitget   | 0.10%    |
| Kraken   | 0.16%    |
| Gate.io  | 0.20%    |
| MEXC     | 0.20%    |
| Coinex   | 0.20%    |
| HTX      | 0.20%    |
| Bitmart  | 0.25%    |

---

## 🎯 Cómo Usar los Bots Entrenados

### 1. Crear Bot

```bash
POST /api/bots
{
  "name": "Mi Bot Aegis",
  "bot_template_id": "aegis_ia",
  "exchange_id": "binance",
  "market_type": "spot",
  "symbol": "BTC/USDT",
  "leverage": 1,
  "strategy_params": {
    "timeframe": "5m",
    "algorithm": "PPO"
  }
}
```

### 2. Ejecutar Ciclo de Trading

```bash
POST /api/aegis/run-cycle
{
  "bot_id": "bot_abc123",
  "exchange_id": "binance",
  "symbol": "BTC/USDT",
  "amount": 0.001,
  "timeframe": "5m",
  "market_type": "spot",
  "leverage": 1
}
```

El bot:
1. Descarga datos OHLCV
2. Calcula indicadores técnicos
3. Usa el modelo entrenado para predecir
4. Ejecuta BUY/SELL si confidence > 60%
5. Guarda en historial

### 3. Ver Historial

```bash
GET /api/aegis/trades?bot_id=bot_abc123
```

### 4. Ver Estadísticas

```bash
GET /api/aegis/stats?bot_id=bot_abc123
```

---

## 🧠 Características del Sistema RL

### Entorno de Trading

- **Estado (Observation):**
  - Returns, log returns
  - SMA (7, 25, 99)
  - EMA (7, 25)
  - RSI
  - MACD, Signal, MACD diff
  - Bollinger Bands width
  - Volume ratio
  - Momentum, Rate of change
  - Volatility
  - High-Low percentage
  - Balance normalizado
  - Holdings normalizados

- **Acciones:**
  - 0 = HOLD (mantener)
  - 1 = BUY (comprar)
  - 2 = SELL (vender)

- **Recompensa:**
  - Profit/Loss del trade
  - Cambio en portfolio value
  - Penalización por overtrading (-0.01 por trade)
  - Comisiones incluidas en cálculo

### Algoritmos Disponibles

1. **PPO (Proximal Policy Optimization)** ⭐ Recomendado
   - Balance entre exploración y explotación
   - Estable y confiable
   - Buen performance en trading

2. **A2C (Advantage Actor-Critic)**
   - Más rápido que PPO
   - Bueno para entrenamientos rápidos

3. **DQN (Deep Q-Network)**
   - Basado en Q-learning
   - Discreto (perfecto para Buy/Sell/Hold)

---

## 📁 Estructura de Archivos

```
/app/backend/bots/
├── Aegis-IA0003.keras              # Modelo Keras original (fallback)
├── aegis_trader.py                 # Sistema de trading
├── aegis_trainer.py                # Sistema de entrenamiento RL
├── trading_env.py                  # Entorno de Gymnasium
├── bot_executor.py                 # Ejecutor de bots
├── trained_models/                 # Modelos entrenados
│   ├── aegis_binance_BTC_USDT_1m_PPO.zip
│   ├── aegis_binance_BTC_USDT_5m_PPO.zip
│   ├── aegis_binance_BTC_USDT_15m_PPO.zip
│   └── ...
└── train_bots.py                   # Script de entrenamiento
```

---

## 🔄 Workflow Completo

1. **Admin registra** y conecta exchange
2. **Admin entrena** modelos (via API o script)
3. **Usuarios crean** bots Aegis
4. **Bots ejecutan** ciclos de trading automáticamente
5. **Sistema guarda** todas las operaciones en historial
6. **Dashboard muestra** estadísticas y P&L

---

## 🎓 Próximos Pasos (Futuro)

- [ ] Integración con vectorbt para backtesting avanzado
- [ ] Integración con Freqtrade para ejecución 24/7
- [ ] Reentrenamiento automático mensual
- [ ] Ensemble de modelos (combinar predicciones)
- [ ] Stop-loss y take-profit dinámicos
- [ ] Portfolio optimization

---

## 📞 Soporte

Para preguntas sobre el sistema de RL:
- Revisa logs en `/var/log/supervisor/backend.err.log`
- Modelos entrenados en `/app/backend/bots/trained_models/`
- Historial de trades en base de datos: `aegis_trades` collection

---

## ⚡ Performance Tips

1. **Empieza con timeframes largos** (1h, 4h) para aprender primero
2. **Usa comisiones reales** siempre en entrenamiento
3. **Entrena con al menos 5000 velas** de datos históricos
4. **Valida con datos out-of-sample** antes de usar en vivo
5. **Comienza con amounts pequeños** hasta validar el bot

---

¡El sistema está listo para entrenar y usar! 🚀
