import ccxt.async_support as ccxt
from typing import Dict, Optional, List
import logging

logger = logging.getLogger(__name__)

# List of supported exchanges
SUPPORTED_EXCHANGES = [
    "binance", "bybit", "okx", "kucoin", "kraken",
    "gateio", "mexc", "coinex", "bingx", "bitget",
    "htx", "bitmart"
]

class ExchangeService:
    """Service for managing exchange connections and operations"""
    
    def __init__(self):
        self.exchanges = {}
    
    async def initialize_exchange(
        self,
        exchange_id: str,
        api_key: str,
        api_secret: str,
        api_passphrase: Optional[str] = None,
        testnet: bool = False
    ):
        """Initialize and return an exchange instance"""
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
                config['options'] = {'defaultType': 'testnet'}
            
            exchange = exchange_class(config)
            
            return exchange
        except Exception as e:
            logger.error(f"Error initializing exchange {exchange_id}: {e}")
            raise Exception(f"Failed to initialize {exchange_id}: {str(e)}")
    
    async def test_connection(self, exchange) -> bool:
        """Test if exchange connection is valid"""
        try:
            await exchange.fetch_balance()
            return True
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            return False
    
    async def get_balance(self, exchange) -> Dict:
        """Get exchange balance"""
        try:
            balance = await exchange.fetch_balance()
            return balance
        except Exception as e:
            logger.error(f"Error fetching balance: {e}")
            raise Exception(f"Failed to fetch balance: {str(e)}")
    
    async def get_markets(self, exchange) -> List[Dict]:
        """Get available markets"""
        try:
            markets = await exchange.load_markets()
            return [{"symbol": symbol, **info} for symbol, info in markets.items()]
        except Exception as e:
            logger.error(f"Error fetching markets: {e}")
            raise Exception(f"Failed to fetch markets: {str(e)}")
    
    async def create_order(
        self,
        exchange,
        symbol: str,
        order_type: str,
        side: str,
        amount: float,
        price: Optional[float] = None,
        market_type: str = "spot",
        leverage: int = 1,
        stop_loss: Optional[float] = None,
        take_profit: Optional[float] = None
    ) -> Dict:
        """Create an order on the exchange"""
        try:
            # Set market type
            if market_type == "futures":
                exchange.options['defaultType'] = 'future'
                if leverage > 1:
                    await exchange.set_leverage(leverage, symbol)
            else:
                exchange.options['defaultType'] = 'spot'
            
            # Create order
            if order_type == "market":
                order = await exchange.create_market_order(symbol, side, amount)
            elif order_type == "limit":
                if not price:
                    raise ValueError("Price required for limit orders")
                order = await exchange.create_limit_order(symbol, side, amount, price)
            else:
                raise ValueError(f"Unsupported order type: {order_type}")
            
            return order
        except Exception as e:
            logger.error(f"Error creating order: {e}")
            raise Exception(f"Failed to create order: {str(e)}")
    
    async def get_ohlcv(self, exchange, symbol: str, timeframe: str = "1h", limit: int = 100) -> List:
        """Get OHLCV data for charting"""
        try:
            ohlcv = await exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
            return ohlcv
        except Exception as e:
            logger.error(f"Error fetching OHLCV: {e}")
            raise Exception(f"Failed to fetch OHLCV: {str(e)}")
    
    async def close_exchange(self, exchange):
        """Close exchange connection"""
        try:
            await exchange.close()
        except Exception as e:
            logger.error(f"Error closing exchange: {e}")
