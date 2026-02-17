from fastapi import FastAPI, APIRouter, HTTPException, Depends, Request, Response
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from datetime import datetime, timezone, timedelta
import uuid
from passlib.context import CryptContext
import aiohttp

# Import models and services
from models import *
from auth import get_current_user, get_db
from encryption import encrypt_data, decrypt_data
from exchange_service import ExchangeService, SUPPORTED_EXCHANGES
from market_service import MarketDataService
from arbitrage_service import ArbitrageService
from clawdbot.brain import ClawdBotBrain

ROOT_DIR = Path(__file__).parent.parent
load_dotenv(ROOT_DIR / 'backend' / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Services
exchange_service = ExchangeService()
market_service = MarketDataService()
arbitrage_service = ArbitrageService()
clawdbot = ClawdBotBrain(db)

# Create the main app
app = FastAPI(title="ProTrade Terminal API")
api_router = APIRouter(prefix="/api")

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ==================== AUTH ENDPOINTS ====================

@api_router.post("/auth/register")
async def register(user_data: UserCreate):
    """Register new user with email and password"""
    # Check if user exists
    existing = await db.users.find_one({"email": user_data.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create user
    user_id = f"user_{uuid.uuid4().hex[:12]}"
    hashed_password = pwd_context.hash(user_data.password)
    
    user_doc = {
        "user_id": user_id,
        "email": user_data.email,
        "name": user_data.name,
        "password_hash": hashed_password,
        "picture": None,
        "role": "user",
        "kyc_status": "pending",
        "account_status": "pending",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.users.insert_one(user_doc)
    
    # Create session
    session_token = f"session_{uuid.uuid4().hex}"
    session_doc = {
        "user_id": user_id,
        "session_token": session_token,
        "expires_at": (datetime.now(timezone.utc) + timedelta(days=7)).isoformat(),
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.user_sessions.insert_one(session_doc)
    
    # Return user without sensitive data
    user_response = {
        "user_id": user_id,
        "email": user_data.email,
        "name": user_data.name,
        "role": "user",
        "kyc_status": "pending",
        "account_status": "pending",
        "created_at": user_doc["created_at"]
    }
    
    response = JSONResponse(content={"user": user_response, "session_token": session_token})
    response.set_cookie(
        key="session_token",
        value=session_token,
        httponly=True,
        secure=True,
        samesite="none",
        path="/",
        max_age=7*24*60*60
    )
    
    return response

@api_router.post("/auth/login")
async def login(credentials: UserLogin):
    """Login with email and password"""
    user_doc = await db.users.find_one({"email": credentials.email})
    
    if not user_doc or not pwd_context.verify(credentials.password, user_doc.get("password_hash", "")):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Create session
    session_token = f"session_{uuid.uuid4().hex}"
    session_doc = {
        "user_id": user_doc["user_id"],
        "session_token": session_token,
        "expires_at": (datetime.now(timezone.utc) + timedelta(days=7)).isoformat(),
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.user_sessions.insert_one(session_doc)
    
    user_response = {
        "user_id": user_doc["user_id"],
        "email": user_doc["email"],
        "name": user_doc["name"],
        "picture": user_doc.get("picture"),
        "kyc_status": user_doc.get("kyc_status", "pending"),
        "created_at": user_doc["created_at"]
    }
    
    response = JSONResponse(content={"user": user_response, "session_token": session_token})
    response.set_cookie(
        key="session_token",
        value=session_token,
        httponly=True,
        secure=True,
        samesite="none",
        path="/",
        max_age=7*24*60*60
    )
    
    return response

@api_router.post("/auth/oauth/session")
async def create_oauth_session(request: Request):
    """Handle OAuth session from Emergent Auth"""
    # REMINDER: DO NOT HARDCODE THE URL, OR ADD ANY FALLBACKS OR REDIRECT URLS, THIS BREAKS THE AUTH
    body = await request.json()
    session_id = body.get("session_id")
    
    if not session_id:
        raise HTTPException(status_code=400, detail="session_id required")
    
    # Fetch session data from Emergent Auth
    async with aiohttp.ClientSession() as session:
        url = "https://demobackend.emergentagent.com/auth/v1/env/oauth/session-data"
        headers = {"X-Session-ID": session_id}
        
        async with session.get(url, headers=headers) as response:
            if response.status != 200:
                raise HTTPException(status_code=401, detail="Invalid session_id")
            
            data = await response.json()
    
    # Check if user exists
    user_doc = await db.users.find_one({"email": data["email"]})
    
    if user_doc:
        user_id = user_doc["user_id"]
    else:
        # Create new user
        user_id = f"user_{uuid.uuid4().hex[:12]}"
        user_doc = {
            "user_id": user_id,
            "email": data["email"],
            "name": data["name"],
            "picture": data.get("picture"),
            "kyc_status": "pending",
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.users.insert_one(user_doc)
    
    # Create session with token from Emergent
    session_doc = {
        "user_id": user_id,
        "session_token": data["session_token"],
        "expires_at": (datetime.now(timezone.utc) + timedelta(days=7)).isoformat(),
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.user_sessions.insert_one(session_doc)
    
    user_response = {
        "user_id": user_id,
        "email": data["email"],
        "name": data["name"],
        "picture": data.get("picture"),
        "kyc_status": user_doc.get("kyc_status", "pending"),
        "created_at": user_doc.get("created_at")
    }
    
    response = JSONResponse(content={"user": user_response, "session_token": data["session_token"]})
    response.set_cookie(
        key="session_token",
        value=data["session_token"],
        httponly=True,
        secure=True,
        samesite="none",
        path="/",
        max_age=7*24*60*60
    )
    
    return response

@api_router.get("/auth/me")
async def get_me(user: dict = Depends(get_current_user)):
    """Get current user"""
    return user

@api_router.post("/auth/logout")
async def logout(request: Request, response: Response):
    """Logout user"""
    session_token = request.cookies.get("session_token")
    if session_token:
        await db.user_sessions.delete_one({"session_token": session_token})
    
    response.delete_cookie("session_token", path="/")
    return {"message": "Logged out"}

# ==================== EXCHANGE ENDPOINTS ====================

@api_router.get("/exchanges")
async def get_supported_exchanges():
    """Get list of supported exchanges"""
    return {"exchanges": SUPPORTED_EXCHANGES}

@api_router.post("/exchanges/keys", response_model=dict)
async def add_exchange_key(key_data: ExchangeApiKeyCreate, user: dict = Depends(get_current_user)):
    """Add exchange API key"""
    # Check if key already exists
    existing = await db.exchange_api_keys.find_one({
        "user_id": user["user_id"],
        "exchange_id": key_data.exchange_id
    })
    
    if existing:
        raise HTTPException(status_code=400, detail="Exchange already connected")
    
    # Test connection
    try:
        exchange = await exchange_service.initialize_exchange(
            key_data.exchange_id,
            key_data.api_key,
            key_data.api_secret,
            key_data.api_passphrase,
            key_data.testnet
        )
        is_connected = await exchange_service.test_connection(exchange)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    # Encrypt sensitive data
    encrypted_secret = encrypt_data(key_data.api_secret)
    encrypted_passphrase = encrypt_data(key_data.api_passphrase) if key_data.api_passphrase else None
    
    key_id = f"key_{uuid.uuid4().hex[:12]}"
    key_doc = {
        "key_id": key_id,
        "user_id": user["user_id"],
        "exchange_id": key_data.exchange_id,
        "api_key": key_data.api_key,
        "api_secret_encrypted": encrypted_secret,
        "api_passphrase_encrypted": encrypted_passphrase,
        "testnet": key_data.testnet,
        "is_connected": is_connected,
        "last_tested": datetime.now(timezone.utc).isoformat(),
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.exchange_api_keys.insert_one(key_doc)
    
    return {
        "key_id": key_id,
        "exchange_id": key_data.exchange_id,
        "is_connected": is_connected,
        "message": "Exchange connected successfully"
    }

@api_router.get("/exchanges/keys")
async def get_exchange_keys(user: dict = Depends(get_current_user)):
    """Get user's exchange keys"""
    keys = await db.exchange_api_keys.find(
        {"user_id": user["user_id"]},
        {"_id": 0, "api_secret_encrypted": 0, "api_passphrase_encrypted": 0}
    ).to_list(100)
    
    return {"keys": keys}

@api_router.delete("/exchanges/keys/{key_id}")
async def delete_exchange_key(key_id: str, user: dict = Depends(get_current_user)):
    """Delete exchange API key"""
    result = await db.exchange_api_keys.delete_one({
        "key_id": key_id,
        "user_id": user["user_id"]
    })
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Key not found")
    
    return {"message": "Key deleted"}

@api_router.get("/exchanges/{exchange_id}/balance")
async def get_exchange_balance(exchange_id: str, user: dict = Depends(get_current_user)):
    """Get exchange balance"""
    key_doc = await db.exchange_api_keys.find_one({
        "user_id": user["user_id"],
        "exchange_id": exchange_id
    }, {"_id": 0})
    
    if not key_doc:
        raise HTTPException(status_code=404, detail="Exchange not connected")
    
    try:
        exchange = await exchange_service.initialize_exchange(
            exchange_id,
            key_doc["api_key"],
            decrypt_data(key_doc["api_secret_encrypted"]),
            decrypt_data(key_doc["api_passphrase_encrypted"]) if key_doc.get("api_passphrase_encrypted") else None,
            key_doc.get("testnet", False)
        )
        
        balance = await exchange_service.get_balance(exchange)
        
        # Calculate total in USD (simplified)
        total_usd = balance.get('total', {}).get('USDT', 0)
        
        return {
            "exchange_id": exchange_id,
            "total_balance_usd": total_usd,
            "balances": balance.get('total', {})
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/exchanges/{exchange_id}/markets")
async def get_exchange_markets(exchange_id: str, user: dict = Depends(get_current_user)):
    """Get exchange markets"""
    key_doc = await db.exchange_api_keys.find_one({
        "user_id": user["user_id"],
        "exchange_id": exchange_id
    }, {"_id": 0})
    
    if not key_doc:
        raise HTTPException(status_code=404, detail="Exchange not connected")
    
    try:
        exchange = await exchange_service.initialize_exchange(
            exchange_id,
            key_doc["api_key"],
            decrypt_data(key_doc["api_secret_encrypted"]),
            decrypt_data(key_doc["api_passphrase_encrypted"]) if key_doc.get("api_passphrase_encrypted") else None,
            key_doc.get("testnet", False)
        )
        
        markets = await exchange_service.get_markets(exchange)
        return {"markets": markets[:100]}  # Limit to first 100
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ==================== BOT ENDPOINTS ====================

@api_router.get("/bots/available")
async def get_available_bots():
    """Get list of available bot templates"""
    from bots.bot_executor import BotExecutor
    executor = BotExecutor()
    bots = executor.get_available_bots()
    return {"bots": bots}

@api_router.post("/bots", response_model=dict)
async def create_bot(bot_data: BotCreate, user: dict = Depends(get_current_user)):
    """Create trading bot"""
    # Check bot limit (20 bots per user)
    bot_count = await db.bots.count_documents({"user_id": user["user_id"]})
    if bot_count >= 20:
        raise HTTPException(status_code=400, detail="Maximum 20 bots allowed per user")
    
    # Verify exchange is connected
    exchange_key = await db.exchange_api_keys.find_one({
        "user_id": user["user_id"],
        "exchange_id": bot_data.exchange_id
    })
    
    if not exchange_key:
        raise HTTPException(status_code=400, detail="Exchange not connected")
    
    bot_id = f"bot_{uuid.uuid4().hex[:12]}"
    bot_doc = {
        "bot_id": bot_id,
        "user_id": user["user_id"],
        "name": bot_data.name,
        "bot_template_id": bot_data.bot_template_id,
        "exchange_id": bot_data.exchange_id,
        "market_type": bot_data.market_type,
        "symbol": bot_data.symbol,
        "leverage": bot_data.leverage,
        "status": "stopped",
        "strategy_params": bot_data.strategy_params,
        "total_profit_usd": 0.0,
        "total_trades": 0,
        "win_rate": 0.0,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.bots.insert_one(bot_doc)
    
    return {
        "bot_id": bot_id,
        "message": "Bot created successfully"
    }

@api_router.get("/bots")
async def get_bots(user: dict = Depends(get_current_user)):
    """Get user's bots"""
    bots = await db.bots.find(
        {"user_id": user["user_id"]},
        {"_id": 0}
    ).to_list(100)
    
    return {"bots": bots}

@api_router.get("/bots/{bot_id}")
async def get_bot(bot_id: str, user: dict = Depends(get_current_user)):
    """Get bot details"""
    bot = await db.bots.find_one(
        {"bot_id": bot_id, "user_id": user["user_id"]},
        {"_id": 0}
    )
    
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")
    
    return bot

@api_router.patch("/bots/{bot_id}")
async def update_bot(bot_id: str, bot_update: BotUpdate, user: dict = Depends(get_current_user)):
    """Update bot configuration"""
    update_data = {k: v for k, v in bot_update.model_dump().items() if v is not None}
    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    result = await db.bots.update_one(
        {"bot_id": bot_id, "user_id": user["user_id"]},
        {"$set": update_data}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Bot not found")
    
    return {"message": "Bot updated"}

@api_router.post("/bots/{bot_id}/start")
async def start_bot(bot_id: str, user: dict = Depends(get_current_user)):
    """Start trading bot"""
    result = await db.bots.update_one(
        {"bot_id": bot_id, "user_id": user["user_id"]},
        {"$set": {
            "status": "running",
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Bot not found")
    
    # TODO: Trigger bot execution in background worker
    return {"message": "Bot started", "status": "running"}

@api_router.post("/bots/{bot_id}/stop")
async def stop_bot(bot_id: str, user: dict = Depends(get_current_user)):
    """Stop trading bot"""
    result = await db.bots.update_one(
        {"bot_id": bot_id, "user_id": user["user_id"]},
        {"$set": {
            "status": "stopped",
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Bot not found")
    
    return {"message": "Bot stopped", "status": "stopped"}

@api_router.delete("/bots/{bot_id}")
async def delete_bot(bot_id: str, user: dict = Depends(get_current_user)):
    """Delete bot"""
    result = await db.bots.delete_one({
        "bot_id": bot_id,
        "user_id": user["user_id"]
    })
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Bot not found")
    
    return {"message": "Bot deleted"}

# ==================== TRADING ENDPOINTS ====================

@api_router.post("/trades")
async def create_trade(trade_data: TradeCreate, user: dict = Depends(get_current_user)):
    """Create manual trade"""
    # Get exchange key
    key_doc = await db.exchange_api_keys.find_one({
        "user_id": user["user_id"],
        "exchange_id": trade_data.exchange_id
    }, {"_id": 0})
    
    if not key_doc:
        raise HTTPException(status_code=404, detail="Exchange not connected")
    
    try:
        # Initialize exchange
        exchange = await exchange_service.initialize_exchange(
            trade_data.exchange_id,
            key_doc["api_key"],
            decrypt_data(key_doc["api_secret_encrypted"]),
            decrypt_data(key_doc["api_passphrase_encrypted"]) if key_doc.get("api_passphrase_encrypted") else None,
            key_doc.get("testnet", False)
        )
        
        # Create order
        order = await exchange_service.create_order(
            exchange,
            trade_data.symbol,
            trade_data.order_type,
            trade_data.side,
            trade_data.amount,
            trade_data.price,
            trade_data.market_type,
            trade_data.leverage or 1,
            trade_data.stop_loss,
            trade_data.take_profit
        )
        
        # Save trade to database
        trade_id = f"trade_{uuid.uuid4().hex[:12]}"
        trade_doc = {
            "trade_id": trade_id,
            "user_id": user["user_id"],
            "bot_id": trade_data.bot_id,
            "exchange_id": trade_data.exchange_id,
            "symbol": trade_data.symbol,
            "order_type": trade_data.order_type,
            "side": trade_data.side,
            "market_type": trade_data.market_type,
            "amount": trade_data.amount,
            "price": order.get('price', trade_data.price),
            "leverage": trade_data.leverage or 1,
            "status": order.get('status', 'open'),
            "order_id": order.get('id'),
            "profit_loss_usd": None,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        await db.trades.insert_one(trade_doc)
        
        return {
            "trade_id": trade_id,
            "order": order,
            "message": "Trade created successfully"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/trades")
async def get_trades(user: dict = Depends(get_current_user), limit: int = 50):
    """Get trade history"""
    trades = await db.trades.find(
        {"user_id": user["user_id"]},
        {"_id": 0}
    ).sort("created_at", -1).limit(limit).to_list(limit)
    
    return {"trades": trades}

@api_router.get("/trades/stats")
async def get_trade_stats(user: dict = Depends(get_current_user)):
    """Get trading statistics"""
    # Get all trades
    trades = await db.trades.find({"user_id": user["user_id"]}, {"_id": 0}).to_list(1000)
    
    total_trades = len(trades)
    total_profit = sum(t.get("profit_loss_usd", 0) for t in trades if t.get("profit_loss_usd"))
    
    winning_trades = len([t for t in trades if t.get("profit_loss_usd", 0) > 0])
    win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0
    
    return {
        "total_trades": total_trades,
        "total_profit_usd": round(total_profit, 2),
        "win_rate": round(win_rate, 2),
        "winning_trades": winning_trades,
        "losing_trades": total_trades - winning_trades
    }

# ==================== ARBITRAGE ENDPOINTS ====================

@api_router.get("/arbitrage/opportunities")
async def get_arbitrage_opportunities(user: dict = Depends(get_current_user)):
    """Find arbitrage opportunities"""
    opportunities = await arbitrage_service.find_arbitrage_opportunities(db, user["user_id"])
    return {"opportunities": opportunities}

@api_router.post("/arbitrage/transfer")
async def transfer_between_exchanges(
    from_exchange: str,
    to_exchange: str,
    currency: str,
    amount: float,
    user: dict = Depends(get_current_user)
):
    """
    Transfer crypto between exchanges for arbitrage
    IMPORTANTE: Esta función requiere que los exchanges soporten withdrawals/deposits
    """
    try:
        # Verificar que ambos exchanges estén conectados
        from_key = await db.exchange_api_keys.find_one({
            "user_id": user["user_id"],
            "exchange_id": from_exchange,
            "is_connected": True
        }, {"_id": 0})
        
        to_key = await db.exchange_api_keys.find_one({
            "user_id": user["user_id"],
            "exchange_id": to_exchange,
            "is_connected": True
        }, {"_id": 0})
        
        if not from_key or not to_key:
            raise HTTPException(status_code=400, detail="Both exchanges must be connected")
        
        # Inicializar exchange origen
        from_exch = await exchange_service.initialize_exchange(
            from_exchange,
            from_key["api_key"],
            decrypt_data(from_key["api_secret_encrypted"]),
            decrypt_data(from_key["api_passphrase_encrypted"]) if from_key.get("api_passphrase_encrypted") else None,
            from_key.get("testnet", False)
        )
        
        # Inicializar exchange destino
        to_exch = await exchange_service.initialize_exchange(
            to_exchange,
            to_key["api_key"],
            decrypt_data(to_key["api_secret_encrypted"]),
            decrypt_data(to_key["api_passphrase_encrypted"]) if to_key.get("api_passphrase_encrypted") else None,
            to_key.get("testnet", False)
        )
        
        # Obtener dirección de depósito del exchange destino
        deposit_address = await to_exch.fetch_deposit_address(currency)
        
        if not deposit_address or not deposit_address.get('address'):
            raise HTTPException(
                status_code=400, 
                detail=f"Could not get deposit address for {currency} on {to_exchange}"
            )
        
        # Realizar withdrawal del exchange origen
        withdrawal = await from_exch.withdraw(
            currency,
            amount,
            deposit_address['address'],
            tag=deposit_address.get('tag'),  # Para monedas como XRP, XLM
            params={}
        )
        
        # Guardar registro de transferencia
        transfer_doc = {
            "transfer_id": f"transfer_{uuid.uuid4().hex[:12]}",
            "user_id": user["user_id"],
            "from_exchange": from_exchange,
            "to_exchange": to_exchange,
            "currency": currency,
            "amount": amount,
            "withdrawal_id": withdrawal.get('id'),
            "status": "pending",
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        await db.arbitrage_transfers.insert_one(transfer_doc)
        
        return {
            "message": "Transfer initiated successfully",
            "transfer_id": transfer_doc["transfer_id"],
            "withdrawal_id": withdrawal.get('id'),
            "estimated_arrival": "10-30 minutes depending on blockchain",
            "warning": "Monitor your deposit on the destination exchange"
        }
        
    except Exception as e:
        logger.error(f"Transfer error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ==================== MARKET DATA ENDPOINTS ====================

@api_router.get("/market/trending")
async def get_trending():
    """Get trending cryptocurrencies"""
    coins = await market_service.get_trending_coins()
    return {"coins": coins}

@api_router.get("/market/prices")
async def get_prices(coin_ids: str):
    """Get current prices for coins"""
    ids = coin_ids.split(',')
    prices = await market_service.get_coin_prices(ids)
    return {"prices": prices}

@api_router.get("/market/search")
async def search_coins(q: str):
    """Search cryptocurrencies"""
    results = await market_service.search_coins(q)
    return {"results": results}

@api_router.get("/market/news")
async def get_news(limit: int = 20):
    """Get crypto news"""
    news = await market_service.get_crypto_news(limit)
    return {"news": news}

@api_router.get("/market/chart/{exchange_id}/{symbol}")
async def get_chart_data(exchange_id: str, symbol: str, timeframe: str = "1h", user: dict = Depends(get_current_user)):
    """Get OHLCV chart data"""
    key_doc = await db.exchange_api_keys.find_one({
        "user_id": user["user_id"],
        "exchange_id": exchange_id
    }, {"_id": 0})
    
    if not key_doc:
        raise HTTPException(status_code=404, detail="Exchange not connected")
    
    try:
        exchange = await exchange_service.initialize_exchange(
            exchange_id,
            key_doc["api_key"],
            decrypt_data(key_doc["api_secret_encrypted"]),
            decrypt_data(key_doc["api_passphrase_encrypted"]) if key_doc.get("api_passphrase_encrypted") else None,
            key_doc.get("testnet", False)
        )
        
        ohlcv = await exchange_service.get_ohlcv(exchange, symbol, timeframe)
        return {"data": ohlcv}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ==================== KYC ENDPOINTS ====================

@api_router.post("/kyc/submit")
async def submit_kyc(kyc_data: KYCSubmission, user: dict = Depends(get_current_user)):
    """Submit KYC documents"""
    # Save KYC submission
    kyc_doc = {
        "user_id": user["user_id"],
        "document_type": kyc_data.document_type,
        "document_number": kyc_data.document_number,
        "document_front_url": kyc_data.document_front_url,
        "document_back_url": kyc_data.document_back_url,
        "selfie_url": kyc_data.selfie_url,
        "address": getattr(kyc_data, 'address', ''),
        "city": getattr(kyc_data, 'city', ''),
        "country": getattr(kyc_data, 'country', ''),
        "postal_code": getattr(kyc_data, 'postal_code', ''),
        "status": "pending",
        "submitted_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.kyc_submissions.insert_one(kyc_doc)
    
    # Update user KYC status
    await db.users.update_one(
        {"user_id": user["user_id"]},
        {"$set": {"kyc_status": "pending"}}
    )
    
    return {"message": "KYC submitted successfully", "status": "pending"}

@api_router.get("/kyc/status")
async def get_kyc_status(user: dict = Depends(get_current_user)):
    """Get KYC status"""
    return {"kyc_status": user.get("kyc_status", "pending")}

# ==================== DASHBOARD STATS ====================

@api_router.get("/dashboard/stats")
async def get_dashboard_stats(user: dict = Depends(get_current_user)):
    """Get dashboard statistics"""
    # Count bots
    total_bots = await db.bots.count_documents({"user_id": user["user_id"]})
    active_bots = await db.bots.count_documents({"user_id": user["user_id"], "status": "running"})
    
    # Count exchanges
    connected_exchanges = await db.exchange_api_keys.count_documents({"user_id": user["user_id"], "is_connected": True})
    
    # Get trade stats
    trades = await db.trades.find({"user_id": user["user_id"]}, {"_id": 0}).to_list(1000)
    total_trades = len(trades)
    total_profit = sum(t.get("profit_loss_usd", 0) for t in trades if t.get("profit_loss_usd"))
    
    return {
        "total_bots": total_bots,
        "active_bots": active_bots,
        "connected_exchanges": connected_exchanges,
        "total_trades": total_trades,
        "total_profit_usd": round(total_profit, 2)
    }

# ==================== ADMIN ENDPOINTS ====================

async def verify_admin(user: dict = Depends(get_current_user)):
    """Verificar que el usuario es administrador"""
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return user

@api_router.get("/admin/stats")
async def get_admin_stats(admin: dict = Depends(verify_admin)):
    """Estadísticas globales para admin"""
    total_users = await db.users.count_documents({})
    
    # Calcular P&L total
    trades = await db.trades.find({}, {"_id": 0, "profit_loss_usd": 1}).to_list(10000)
    total_pnl = sum(t.get("profit_loss_usd", 0) for t in trades if t.get("profit_loss_usd"))
    
    # Bots activos
    active_bots = await db.bots.count_documents({"status": "running"})
    
    return {
        "total_users": total_users,
        "total_pnl": round(total_pnl, 2),
        "active_bots": active_bots
    }

@api_router.get("/admin/users")
async def get_all_users(admin: dict = Depends(verify_admin)):
    """Lista de todos los usuarios con estadísticas"""
    users = await db.users.find({}, {"_id": 0, "password_hash": 0}).to_list(1000)
    
    # Agregar estadísticas por usuario
    for user in users:
        # Bots count
        user["bot_count"] = await db.bots.count_documents({"user_id": user["user_id"]})
        
        # P&L
        trades = await db.trades.find({"user_id": user["user_id"]}, {"_id": 0, "profit_loss_usd": 1}).to_list(1000)
        user["total_pnl"] = sum(t.get("profit_loss_usd", 0) for t in trades if t.get("profit_loss_usd"))
        
        # Status
        user["status"] = user.get("account_status", "active")
    
    return {"users": users}

@api_router.get("/admin/pending-users")
async def get_pending_users(admin: dict = Depends(verify_admin)):
    """Usuarios pendientes de aprobación"""
    users = await db.users.find(
        {"account_status": "pending"},
        {"_id": 0, "password_hash": 0}
    ).to_list(100)
    
    return {"users": users}

@api_router.post("/admin/approve-user/{user_id}")
async def approve_user(user_id: str, admin: dict = Depends(verify_admin)):
    """Aprobar usuario"""
    result = await db.users.update_one(
        {"user_id": user_id},
        {"$set": {"account_status": "active"}}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {"message": "User approved"}

@api_router.post("/admin/reject-user/{user_id}")
async def reject_user(user_id: str, admin: dict = Depends(verify_admin)):
    """Rechazar usuario"""
    result = await db.users.update_one(
        {"user_id": user_id},
        {"$set": {"account_status": "rejected"}}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {"message": "User rejected"}

# ==================== CLAWDBOT ENDPOINTS ====================

@api_router.post("/clawdbot/chat")
async def chat_with_clawdbot(message: str, context: Optional[Dict] = None, user: dict = Depends(get_current_user)):
    """Chat con ClawdBot"""
    if context is None:
        context = {}
    
    response = await clawdbot.process_message(user["user_id"], message, context)
    
    return {
        "response": response,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

@api_router.get("/clawdbot/history")
async def get_clawdbot_history(user: dict = Depends(get_current_user)):
    """Historial de conversación con ClawdBot"""
    history = await clawdbot.get_conversation_history(user["user_id"])
    return {"history": history}

@api_router.post("/clawdbot/add-knowledge")
async def add_clawdbot_knowledge(category: str, data: str, admin: dict = Depends(verify_admin)):
    """Agregar conocimiento a ClawdBot (solo admin)"""
    await clawdbot.add_knowledge(category, data)
    return {"message": "Knowledge added successfully"}

@api_router.post("/clawdbot/execute-trade")
async def clawdbot_execute_trade(
    exchange_id: str,
    symbol: str,
    side: str,
    amount: float,
    user: dict = Depends(get_current_user)
):
    """ClawdBot ejecuta un trade por el usuario"""
    try:
        # Ejecutar trade
        trade_data = TradeCreate(
            exchange_id=exchange_id,
            symbol=symbol,
            order_type="market",
            side=side,
            market_type="spot",
            amount=amount
        )
        
        # Reutilizar endpoint de trading
        key_doc = await db.exchange_api_keys.find_one({
            "user_id": user["user_id"],
            "exchange_id": exchange_id
        }, {"_id": 0})
        
        if not key_doc:
            raise HTTPException(status_code=404, detail="Exchange not connected")
        
        exchange = await exchange_service.initialize_exchange(
            exchange_id,
            key_doc["api_key"],
            decrypt_data(key_doc["api_secret_encrypted"]),
            decrypt_data(key_doc["api_passphrase_encrypted"]) if key_doc.get("api_passphrase_encrypted") else None,
            key_doc.get("testnet", False)
        )
        
        order = await exchange_service.create_order(
            exchange,
            symbol,
            "market",
            side,
            amount
        )
        
        # Guardar en DB
        trade_id = f"trade_{uuid.uuid4().hex[:12]}"
        trade_doc = {
            "trade_id": trade_id,
            "user_id": user["user_id"],
            "bot_id": None,
            "exchange_id": exchange_id,
            "symbol": symbol,
            "order_type": "market",
            "side": side,
            "market_type": "spot",
            "amount": amount,
            "price": order.get('price', 0),
            "leverage": 1,
            "status": order.get('status', 'open'),
            "order_id": order.get('id'),
            "executed_by": "clawdbot",
            "profit_loss_usd": None,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        await db.trades.insert_one(trade_doc)
        
        return {
            "message": f"Trade executed by ClawdBot: {side} {amount} {symbol}",
            "trade_id": trade_id,
            "order": order
        }
        
    except Exception as e:
        logger.error(f"ClawdBot trade error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Include the router
app.include_router(api_router)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
