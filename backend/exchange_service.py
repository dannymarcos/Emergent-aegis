import ccxt
from typing import Dict, List, Optional
import logging
from motor.motor_asyncio import AsyncIOMotorDatabase
from encryption import decrypt_data

logger = logging.getLogger(__name__)

# Supported exchanges
SUPPORTED_EXCHANGES = [
    'binance',
    'bybit',
    'okx',
    'kucoin',
    'kraken',
    'gateio',
    'mexc',
    'coinex',
    'bingx',
    'bitget',
    'htx',
    'bitmart'
]

class ExchangeService:
    def __init__(self):
        self.exchanges: Dict[str, ccxt.Exchange] = {}
    
    async def initialize_exchange(self, exchange_id: str, api_key: str, api_secret: str, 
                                  api_passphrase: Optional[str] = None, testnet: bool = False) -> ccxt.Exchange:
        """
        Initialize exchange with API credentials
        """
        try:
            exchange_class = getattr(ccxt, exchange_id)
            
            config = {
                'apiKey': api_key,
                'secret': api_secret,
                'enableRateLimit': True,
            }
            
            if api_passphrase:
                config['password'] = api_passphrase
            
            if testnet:
                config['sandbox'] = True
            
            exchange = exchange_class(config)
            await exchange.load_markets()
            
            return exchange
        except Exception as e:
            logger.error(f"Failed to initialize {exchange_id}: {e}")
            raise Exception(f"Failed to connect to {exchange_id}: {str(e)}")
    
    async def test_connection(self, exchange: ccxt.Exchange) -> bool:
        """
        Test exchange connection by fetching balance
        """
        try:
            await exchange.fetch_balance()
            return True
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            return False

    def get_capabilities(self, exchange: ccxt.Exchange) -> Dict:
        """Expose the exchange capabilities relevant for trading/billing checks."""
        has = getattr(exchange, "has", {}) or {}
        return {
            "fetch_balance": bool(has.get("fetchBalance")),
            "create_order": bool(has.get("createOrder")),
            "fetch_ohlcv": bool(has.get("fetchOHLCV")),
            "fetch_ticker": bool(has.get("fetchTicker")),
            "withdraw": bool(has.get("withdraw")),
            "set_leverage": bool(has.get("setLeverage")),
            "billing_supported": bool(has.get("fetchBalance")) and bool(has.get("createOrder")),
            "auto_settlement_supported": bool(has.get("withdraw")),
        }
    
    async def get_balance(self, exchange: ccxt.Exchange, market_type: str = 'spot') -> Dict:
        """
        Get account balance
        """
        try:
            params = {}
            if market_type == 'futures':
                params = {'type': 'future'}
            
            balance = await exchange.fetch_balance(params)
            return balance
        except Exception as e:
            logger.error(f"Failed to fetch balance: {e}")
            return {}
    
    async def get_ticker(self, exchange: ccxt.Exchange, symbol: str) -> Dict:
        """
        Get ticker data for symbol
        """
        try:
            ticker = await exchange.fetch_ticker(symbol)
            return ticker
        except Exception as e:
            logger.error(f"Failed to fetch ticker {symbol}: {e}")
            return {}
    
    async def create_order(self, exchange: ccxt.Exchange, symbol: str, order_type: str, 
                          side: str, amount: float, price: Optional[float] = None,
                          market_type: str = 'spot', leverage: int = 1,
                          stop_loss: Optional[float] = None,
                          take_profit: Optional[float] = None) -> Dict:
        """
        Create trading order
        """
        try:
            params = {}
            
            # Set leverage for futures
            if market_type == 'futures' and leverage > 1:
                if exchange.has.get('setLeverage'):
                    await exchange.set_leverage(leverage, symbol)
            
            # Add stop loss and take profit
            if stop_loss:
                params['stopLoss'] = {'triggerPrice': stop_loss}
            if take_profit:
                params['takeProfit'] = {'triggerPrice': take_profit}
            
            # Create order
            if order_type == 'market':
                order = await exchange.create_market_order(symbol, side, amount, params)
            else:
                order = await exchange.create_limit_order(symbol, side, amount, price, params)
            
            return order
        except Exception as e:
            logger.error(f"Failed to create order: {e}")
            raise Exception(f"Order creation failed: {str(e)}")
    
    async def get_markets(self, exchange: ccxt.Exchange) -> List[str]:
        """
        Get all available markets/symbols
        """
        try:
            markets = await exchange.load_markets()
            return list(markets.keys())
        except Exception as e:
            logger.error(f"Failed to fetch markets: {e}")
            return []
    
    async def get_order_book(self, exchange: ccxt.Exchange, symbol: str) -> Dict:
        """
        Get order book for symbol
        """
        try:
            order_book = await exchange.fetch_order_book(symbol)
            return order_book
        except Exception as e:
            logger.error(f"Failed to fetch order book: {e}")
            return {}
    
    async def get_ohlcv(self, exchange: ccxt.Exchange, symbol: str, timeframe: str = '1h', limit: int = 100) -> List:
        """
        Get OHLCV candlestick data
        """
        try:
            ohlcv = await exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
            return ohlcv
        except Exception as e:
            logger.error(f"Failed to fetch OHLCV: {e}")
            return []
