# Bot Integration Guide

## Instrucciones para tu Bot de Trading

Tu bot (.mts) debe colocarse en la carpeta `/app/backend/bots/` con el nombre `trading_bot.mts`.

### Estructura del Bot

El bot tiene acceso a las siguientes funciones a través de la API:

#### 1. Comprar (Buy)
```javascript
// Tu bot puede llamar al endpoint de trading para comprar
POST /api/trades
{
  "exchange_id": "binance",
  "symbol": "BTC/USDT",
  "order_type": "market",
  "side": "buy",
  "market_type": "spot",
  "amount": 0.001,
  "leverage": 1
}
```

#### 2. Vender (Sell)
```javascript
// Tu bot puede llamar al endpoint de trading para vender
POST /api/trades
{
  "exchange_id": "binance",
  "symbol": "BTC/USDT",
  "order_type": "market",
  "side": "sell",
  "market_type": "spot",
  "amount": 0.001,
  "leverage": 1
}
```

#### 3. Hold
Tu bot simplemente espera y no ejecuta ninguna orden.

### API Disponible para tu Bot

Tu bot puede acceder a:

1. **Balance de Exchange**: `GET /api/exchanges/{exchange_id}/balance`
2. **Precio Actual**: `GET /api/market/chart/{exchange_id}/{symbol}`
3. **Crear Orden**: `POST /api/trades`
4. **Ver Órdenes**: `GET /api/trades`

### Conexión a Múltiples Exchanges

La plataforma soporta los siguientes exchanges:
- Binance
- Bybit
- OKX
- KuCoin
- Kraken
- Gate.io
- MEXC
- Coinex
- BingX
- Bitget
- HTX
- Bitmart

Cada usuario puede conectar sus propias API keys de cualquiera de estos exchanges.

### Apalancamiento (Leverage)

Para operar con apalancamiento en futuros:
```javascript
{
  "market_type": "futures",
  "leverage": 10,  // 10x apalancamiento
  "symbol": "BTC/USDT:USDT"  // Nota: símbolo de futuros
}
```

### Ejemplo de Integración

```javascript
// trading_bot.mts
const API_URL = process.env.REACT_APP_BACKEND_URL + '/api';

async function executeTrade(botConfig, signal) {
  if (signal === 'BUY') {
    await fetch(`${API_URL}/trades`, {
      method: 'POST',
      headers: { 
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${botConfig.sessionToken}`
      },
      body: JSON.stringify({
        bot_id: botConfig.bot_id,
        exchange_id: botConfig.exchange_id,
        symbol: botConfig.symbol,
        order_type: 'market',
        side: 'buy',
        market_type: botConfig.market_type,
        amount: botConfig.amount,
        leverage: botConfig.leverage
      })
    });
  }
}
```

### Notas Importantes

1. El bot debe autenticarse usando el `session_token` del usuario
2. Solo puede operar en exchanges que el usuario haya conectado
3. Respeta los límites de la API de cada exchange
4. El sistema ejecuta hasta 20 instancias de bots por usuario simultáneamente
5. Cada bot está asociado a un usuario y a un exchange específico

### Estado del Bot

Los bots tienen 3 estados:
- `stopped`: El bot no está ejecutando operaciones
- `running`: El bot está activo y ejecutando la estrategia
- `error`: El bot encontró un error y se detuvo

El usuario puede iniciar/detener bots desde el dashboard.
