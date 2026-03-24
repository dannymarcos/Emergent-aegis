import fs from 'fs';

const BOT_ID = process.env.BOT_ID || 'bot_03';
const SYMBOL = process.env.SYMBOL || 'BTC/USDT';
const EXCHANGE_ID = process.env.EXCHANGE_ID || 'paper';
const MARKET_TYPE = process.env.MARKET_TYPE || 'spot';
const LEVERAGE = Number(process.env.LEVERAGE || '1');
const RAW_CONFIG = process.env.BOT_CONFIG || '{}';

function parseConfig() {
  try {
    return JSON.parse(RAW_CONFIG);
  } catch (error) {
    return {};
  }
}

function generateSignal() {
  const config = parseConfig();
  const amount = Number(config.amount_per_order || config.position_size_usd || 100);

  const signal = {
    action: 'HOLD',
    symbol: SYMBOL,
    exchange_id: EXCHANGE_ID,
    market_type: MARKET_TYPE,
    leverage: MARKET_TYPE === 'futures' ? LEVERAGE : 1,
    position_size_usd: amount,
    order_type: 'market',
    metadata: {
      generated_by: BOT_ID,
      training_required: true,
      libraries: ['Stable-Baselines3', 'FinRL', 'vectorbt', 'Freqtrade']
    }
  };

  fs.writeFileSync(`/tmp/${BOT_ID}_signal.json`, JSON.stringify(signal, null, 2));
  console.log(`[${BOT_ID}] Prepared signal for ${SYMBOL} on ${EXCHANGE_ID} (${MARKET_TYPE})`);
}

try {
  generateSignal();
  process.exit(0);
} catch (error) {
  console.error('Error:', error);
  process.exit(1);
}
