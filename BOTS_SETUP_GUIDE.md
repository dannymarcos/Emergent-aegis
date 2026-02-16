# Guía de Configuración de los 20 Bots

## 📁 Estructura de Carpetas

Tus 20 bots deben colocarse en la siguiente estructura:

```
/app/backend/bots/
├── bot_executor.py          # Motor de ejecución (YA CREADO)
├── bot_manager.py           # Gestor de bots (YA CREADO)
├── user_bots/               # TUS 20 BOTS AQUÍ
│   ├── bot_01.mts
│   ├── bot_02.mts
│   ├── bot_03.mts
│   ├── bot_04.mts
│   ├── bot_05.mts
│   ├── bot_06.mts
│   ├── bot_07.mts
│   ├── bot_08.mts
│   ├── bot_09.mts
│   ├── bot_10.mts
│   ├── bot_11.mts
│   ├── bot_12.mts
│   ├── bot_13.mts
│   ├── bot_14.mts
│   ├── bot_15.mts
│   ├── bot_16.mts
│   ├── bot_17.mts
│   ├── bot_18.mts
│   ├── bot_19.mts
│   └── bot_20.mts
└── config/
    └── bot_config.json      # Configuración de cada bot
```

## 🔧 Paso 1: Coloca tus Bots

Copia tus 20 archivos .mts a la carpeta `/app/backend/bots/user_bots/`

Renómbralos como: `bot_01.mts`, `bot_02.mts`, ... `bot_20.mts`

## ⚙️ Paso 2: Configura cada Bot

Edita el archivo `/app/backend/bots/config/bot_config.json`:

```json
{
  "bot_01": {
    "name": "Grid Trading Bot",
    "description": "Estrategia de grid trading para mercados laterales",
    "default_params": {
      "grid_levels": 10,
      "price_range": 5
    }
  },
  "bot_02": {
    "name": "DCA Bot",
    "description": "Dollar Cost Averaging automático",
    "default_params": {
      "interval": "1h",
      "amount_per_order": 100
    }
  },
  "bot_03": {
    "name": "Scalping Bot",
    "description": "Trading de alta frecuencia",
    "default_params": {
      "profit_target": 0.5,
      "stop_loss": 0.3
    }
  }
  // ... configura todos tus 20 bots
}
```

## 📤 Paso 3: Formato de Salida de tus Bots

Tus bots deben exportar señales en este formato:

### Opción A: Archivo JSON (Recomendado)
Tu bot escribe un archivo `/tmp/bot_XX_signal.json`:

```json
{
  "action": "BUY",
  "symbol": "BTC/USDT",
  "amount": 0.001,
  "order_type": "market",
  "price": null,
  "stop_loss": 45000,
  "take_profit": 50000,
  "leverage": 1,
  "market_type": "spot"
}
```

Acciones válidas: `"BUY"`, `"SELL"`, `"HOLD"`, `"CLOSE"`

### Opción B: Stdout (Alternativa)
Tu bot imprime a stdout:

```
SIGNAL:BUY:BTC/USDT:0.001:market:spot:1
SIGNAL:SELL:ETH/USDT:0.01:limit:spot:1:2500
SIGNAL:HOLD
```

Formato: `SIGNAL:ACTION:SYMBOL:AMOUNT:ORDER_TYPE:MARKET_TYPE:LEVERAGE[:PRICE]`

## 🔌 Paso 4: API Disponible para tus Bots

Si tus bots necesitan consultar información, pueden usar:

### Variables de Entorno Disponibles
```bash
BOT_ID=bot_01
USER_ID=user_abc123
EXCHANGE_ID=binance
SESSION_TOKEN=session_xyz
API_URL=https://bot-trading-platform-1.preview.emergentagent.com/api
```

### Endpoints API
```bash
# Balance de cuenta
curl "$API_URL/exchanges/$EXCHANGE_ID/balance" \
  -H "Authorization: Bearer $SESSION_TOKEN"

# Precio actual
curl "$API_URL/market/chart/$EXCHANGE_ID/BTC%2FUSDT?timeframe=1h"

# Crear orden manualmente
curl -X POST "$API_URL/trades" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $SESSION_TOKEN" \
  -d '{
    "exchange_id": "'$EXCHANGE_ID'",
    "symbol": "BTC/USDT",
    "order_type": "market",
    "side": "buy",
    "market_type": "spot",
    "amount": 0.001
  }'
```

## 🚀 Paso 5: Ejecución

El sistema ejecuta cada bot así:

```bash
# Para bots Node.js/TypeScript
node --experimental-modules /app/backend/bots/user_bots/bot_01.mts

# Si tus bots necesitan ts-node
ts-node /app/backend/bots/user_bots/bot_01.mts
```

### Variables que recibe cada bot:
- `BOT_ID`: ID del bot (bot_01, bot_02, etc.)
- `USER_ID`: ID del usuario dueño del bot
- `EXCHANGE_ID`: Exchange donde opera
- `SESSION_TOKEN`: Token de autenticación
- `BOT_CONFIG`: JSON con configuración del bot
- `SYMBOL`: Par de trading (BTC/USDT, etc.)
- `MARKET_TYPE`: spot o futures
- `LEVERAGE`: Apalancamiento configurado

## 📊 Paso 6: Logs y Monitoreo

Los logs de cada bot se guardan en:
```
/var/log/bots/bot_01.log
/var/log/bots/bot_02.log
...
/var/log/bots/bot_20.log
```

Ver logs en tiempo real:
```bash
tail -f /var/log/bots/bot_01.log
```

## 🔄 Ciclo de Vida

1. Usuario crea un bot en la UI y selecciona uno de los 20 bots disponibles
2. Usuario configura: exchange, símbolo, leverage, parámetros
3. Usuario presiona "Start"
4. Sistema ejecuta el bot correspondiente cada X segundos
5. Bot analiza mercado y genera señal
6. Sistema lee la señal y ejecuta la orden en el exchange
7. Se actualiza P&L y estadísticas

## ⚠️ Importante

### Requisitos de tus Bots:
- ✅ Deben terminar su ejecución (no pueden correr infinitamente)
- ✅ Deben manejar errores sin crashear
- ✅ Deben generar señales en el formato especificado
- ✅ No deben hacer llamadas directas a exchanges (usa la API de la plataforma)

### Límites:
- Tiempo máximo de ejecución por bot: 60 segundos
- Intervalo mínimo entre ejecuciones: 10 segundos
- Memoria máxima: 512MB por bot

## 🆘 Troubleshooting

### Mi bot no se ejecuta
```bash
# Verifica permisos
chmod +x /app/backend/bots/user_bots/bot_XX.mts

# Verifica sintaxis
node --check /app/backend/bots/user_bots/bot_XX.mts

# Ve los logs
tail -f /var/log/bots/bot_XX.log
```

### Mi bot genera señales pero no se ejecutan
```bash
# Verifica el formato de salida
cat /tmp/bot_XX_signal.json

# Verifica la conexión al exchange
curl "$API_URL/exchanges/$EXCHANGE_ID/balance" -H "Authorization: Bearer $SESSION_TOKEN"
```

## 📝 Ejemplo Completo de Bot

```typescript
// /app/backend/bots/user_bots/bot_01.mts
import fs from 'fs';

// Leer variables de entorno
const BOT_ID = process.env.BOT_ID;
const EXCHANGE_ID = process.env.EXCHANGE_ID;
const SYMBOL = process.env.SYMBOL;
const API_URL = process.env.API_URL;
const SESSION_TOKEN = process.env.SESSION_TOKEN;

async function main() {
  try {
    // 1. Obtener precio actual
    const response = await fetch(
      `${API_URL}/market/chart/${EXCHANGE_ID}/${encodeURIComponent(SYMBOL)}?timeframe=1h`,
      {
        headers: { Authorization: `Bearer ${SESSION_TOKEN}` }
      }
    );
    const chartData = await response.json();
    
    // 2. Tu lógica de trading aquí
    const lastCandle = chartData.data[chartData.data.length - 1];
    const [timestamp, open, high, low, close, volume] = lastCandle;
    
    // Ejemplo simple: comprar si el precio sube
    let action = 'HOLD';
    if (close > open * 1.01) {
      action = 'BUY';
    } else if (close < open * 0.99) {
      action = 'SELL';
    }
    
    // 3. Generar señal
    const signal = {
      action,
      symbol: SYMBOL,
      amount: 0.001,
      order_type: 'market',
      market_type: 'spot',
      leverage: 1
    };
    
    // 4. Escribir señal
    fs.writeFileSync(
      `/tmp/${BOT_ID}_signal.json`,
      JSON.stringify(signal, null, 2)
    );
    
    console.log(`Signal generated: ${action}`);
    process.exit(0);
  } catch (error) {
    console.error('Bot error:', error);
    process.exit(1);
  }
}

main();
```

## ✅ Checklist Final

Antes de arrancar tus bots, verifica:

- [ ] Los 20 archivos .mts están en `/app/backend/bots/user_bots/`
- [ ] El archivo `bot_config.json` está configurado
- [ ] Tus bots generan señales en el formato correcto
- [ ] Has probado cada bot individualmente
- [ ] Los logs se están generando correctamente
- [ ] Las API keys de exchanges están configuradas en la UI

¡Listo! Ahora puedes gestionar tus 20 bots desde la interfaz web.
