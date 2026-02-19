from pydantic import BaseModel, Field, EmailStr, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum

class BotStatus(str, Enum):
    STOPPED = "stopped"
    RUNNING = "running"
    ERROR = "error"

class OrderType(str, Enum):
    MARKET = "market"
    LIMIT = "limit"
    STOP_LOSS = "stop_loss"
    TAKE_PROFIT = "take_profit"

class OrderSide(str, Enum):
    BUY = "buy"
    SELL = "sell"

class MarketType(str, Enum):
    SPOT = "spot"
    FUTURES = "futures"

class KYCStatus(str, Enum):
    PENDING = "pending"
    VERIFIED = "verified"
    REJECTED = "rejected"

# User Models
class UserCreate(BaseModel):
    email: EmailStr
    password: str
    name: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    user_id: str
    email: str
    name: str
    picture: Optional[str] = None
    role: str = "user"
    kyc_status: str = "pending"
    account_status: str = "active"
    created_at: datetime

class UserSession(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    user_id: str
    session_token: str
    expires_at: datetime
    created_at: datetime

# Exchange Models
class ExchangeApiKeyCreate(BaseModel):
    exchange_id: str
    api_key: str
    api_secret: str
    api_passphrase: Optional[str] = None
    testnet: bool = False

class ExchangeApiKey(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    key_id: str
    user_id: str
    exchange_id: str
    api_key: str
    api_secret_encrypted: str
    api_passphrase_encrypted: Optional[str] = None
    testnet: bool = False
    is_connected: bool = False
    last_tested: Optional[datetime] = None
    created_at: datetime

class ExchangeBalance(BaseModel):
    exchange_id: str
    total_balance_usd: float
    balances: Dict[str, float]

# Bot Models
class BotCreate(BaseModel):
    name: str
    bot_template_id: str
    exchange_id: str
    market_type: MarketType
    symbol: str
    leverage: Optional[int] = 1
    strategy_params: Optional[Dict[str, Any]] = {}
    paper_trading: bool = True  # Default to paper trading (modo ficticio)
    trade_amount: float = 0.001  # Cantidad a operar por ciclo

class BotUpdate(BaseModel):
    name: Optional[str] = None
    symbol: Optional[str] = None
    leverage: Optional[int] = None
    strategy_params: Optional[Dict[str, Any]] = None

class Bot(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    bot_id: str
    user_id: str
    name: str
    bot_template_id: str
    exchange_id: str
    market_type: str
    symbol: str
    leverage: int = 1
    status: str = "stopped"
    strategy_params: Dict[str, Any] = {}
    paper_trading: bool = True
    trade_amount: float = 0.001
    paper_balance: float = 10000.0  # Balance ficticio inicial
    total_profit_usd: float = 0.0
    total_trades: int = 0
    win_rate: float = 0.0
    created_at: datetime
    updated_at: datetime

# Trade Models
class TradeCreate(BaseModel):
    bot_id: Optional[str] = None
    exchange_id: str
    symbol: str
    order_type: OrderType
    side: OrderSide
    market_type: MarketType
    amount: float
    price: Optional[float] = None
    leverage: Optional[int] = 1
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None

class Trade(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    trade_id: str
    user_id: str
    bot_id: Optional[str] = None
    exchange_id: str
    symbol: str
    order_type: str
    side: str
    market_type: str
    amount: float
    price: float
    leverage: int
    status: str
    profit_loss_usd: Optional[float] = None
    created_at: datetime

# Arbitrage Models
class ArbitrageOpportunity(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    symbol: str
    buy_exchange: str
    sell_exchange: str
    buy_price: float
    sell_price: float
    profit_percentage: float
    timestamp: datetime

# KYC Models
class KYCSubmission(BaseModel):
    document_type: str
    document_number: str
    document_front_url: str
    document_back_url: Optional[str] = None
    selfie_url: str
    address: Optional[str] = None
    city: Optional[str] = None
    country: Optional[str] = None
    postal_code: Optional[str] = None

# Market Data Models
class CryptoPrice(BaseModel):
    symbol: str
    price_usd: float
    price_change_24h: float
    volume_24h: float
    market_cap: Optional[float] = None

class NewsItem(BaseModel):
    title: str
    description: str
    url: str
    source: str
    published_at: datetime
    image_url: Optional[str] = None
