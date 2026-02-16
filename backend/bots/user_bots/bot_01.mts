import fs from 'fs';

// Ejemplo de bot simple
const BOT_ID = process.env.BOT_ID || 'bot_01';
const SYMBOL = process.env.SYMBOL || 'BTC/USDT';

function generateSignal() {
  // Lógica simple: generar señal aleatoria para demo
  const actions = ['BUY', 'SELL', 'HOLD'];
  const action = actions[Math.floor(Math.random() * actions.length)];
  
  const signal = {
    action,
    symbol: SYMBOL,
    amount: 0.001,
    order_type: 'market',
    market_type: 'spot',
    leverage: 1
  };
  
  // Escribir señal
  fs.writeFileSync(
    `/tmp/${BOT_ID}_signal.json`,
    JSON.stringify(signal, null, 2)
  );
  
  console.log(`[${BOT_ID}] Signal generated: ${action} ${SYMBOL}`);
}

try {
  generateSignal();
  process.exit(0);
} catch (error) {
  console.error('Error:', error);
  process.exit(1);
}