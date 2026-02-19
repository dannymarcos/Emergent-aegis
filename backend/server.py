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
    
    # ⭐ MODIFICACIÓN: Verificar si es el primer usuario
    user_count = await db.users.count_documents({})
    is_first_user = (user_count == 0)
    
    # Create user
    user_id = f"user_{uuid.uuid4().hex[:12]}"
    hashed_password = pwd_context.hash(user_data.password)
    user_doc = {
        "user_id": user_id,
        "email": user_data.email,
        "name": user_data.name,
        "password_hash": hashed_password,
        "picture": None,
        "role": "admin" if is_first_user else "user",  # ⭐ Primer usuario = admin
        "kyc_status": "pending",
        "account_status": "active" if is_first_user else "pending",  # ⭐ Admin activo inmediatamente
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
        "role": user_doc["role"],
        "kyc_status": "pending",
        "account_status": user_doc["account_status"],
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
        "role": user_doc.get("role", "user"),  # ⭐ Incluir role en response
        "kyc_status": user_doc.get("kyc_status", "pending"),
        "account_status": user_doc.get("account_status", "active"),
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
        # ⭐ Verificar si es el primer usuario
        user_count = await db.users.count_documents({})
        is_first_user = (user_count == 0)
        
        # Create new user
        user_id = f"user_{uuid.uuid4().hex[:12]}"
        user_doc = {
            "user_id": user_id,
            "email": data["email"],
            "name": data["name"],
            "picture": data.get("picture"),
            "role": "admin" if is_first_user else "user",  # ⭐ Primer usuario = admin
            "kyc_status": "pending",
            "account_status": "active" if is_first_user else "pending",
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
        "role": user_doc.get("role", "user"),
        "kyc_status": user_doc.get("kyc_status", "pending"),
        "account_status": user_doc.get("account_status", "active"),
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
        "paper_trading": bot_data.paper_trading,
        "trade_amount": bot_data.trade_amount,
        "paper_balance": 10000.0,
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

# ==================== AEGIS BOT ENDPOINTS ====================

# Initialize Aegis Trader and Trainer (lazy loading)
aegis_trader = None
aegis_trainer = None

def get_aegis_trader():
    global aegis_trader
    if aegis_trader is None:
        from bots.aegis_trader import AegisTrader
        aegis_trader = AegisTrader(db, exchange_service)
    return aegis_trader

def get_aegis_trainer():
    global aegis_trainer
    if aegis_trainer is None:
        from bots.aegis_trainer import AegisTrainer
        aegis_trainer = AegisTrainer(exchange_service)
    return aegis_trainer

@api_router.post("/aegis/run-cycle")
async def run_aegis_cycle(
    bot_id: str,
    exchange_id: str,
    symbol: str,
    amount: float,
    timeframe: str = "5m",
    market_type: str = "spot",
    leverage: int = 1,
    paper_trading: bool = True,
    user: dict = Depends(get_current_user)
):
    """Ejecutar un ciclo de trading con Aegis Bot"""
    # Get bot config
    bot = await db.bots.find_one({"bot_id": bot_id, "user_id": user["user_id"]}, {"_id": 0})
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")
    
    # Use bot's paper_trading setting if not specified
    paper_trading = bot.get("paper_trading", paper_trading)
    amount = bot.get("trade_amount", amount)
    
    # Get exchange credentials
    key_doc = await db.exchange_api_keys.find_one({
        "user_id": user["user_id"],
        "exchange_id": exchange_id
    }, {"_id": 0})
    
    if not key_doc:
        raise HTTPException(status_code=404, detail="Exchange not connected")
    
    try:
        # Initialize exchange
        exchange = await exchange_service.initialize_exchange(
            exchange_id,
            key_doc["api_key"],
            decrypt_data(key_doc["api_secret_encrypted"]),
            decrypt_data(key_doc["api_passphrase_encrypted"]) if key_doc.get("api_passphrase_encrypted") else None,
            key_doc.get("testnet", False)
        )
        
        # Get Aegis trader instance
        trader = get_aegis_trader()
        
        # Run trading cycle
        result = await trader.run_trading_cycle(
            exchange, symbol, amount, timeframe,
            market_type, leverage, user["user_id"], bot_id, paper_trading
        )
        
        # Add paper_trading info to result
        result['paper_trading'] = paper_trading
        result['mode'] = 'PAPER TRADING (Dinero Ficticio)' if paper_trading else 'REAL TRADING (Dinero Real)'
        
        return result
        
    except Exception as e:
        logger.error(f"Error in Aegis trading cycle: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/aegis/trades")
async def get_aegis_trades(
    bot_id: Optional[str] = None,
    limit: int = 100,
    user: dict = Depends(get_current_user)
):
    """Obtener historial de trades del bot Aegis"""
    try:
        trader = get_aegis_trader()
        trades = await trader.get_trade_history(
            user_id=user["user_id"],
            bot_id=bot_id,
            limit=limit
        )
        return {"trades": trades}
    except Exception as e:
        logger.error(f"Error fetching Aegis trades: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/aegis/stats")
async def get_aegis_stats(
    bot_id: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Obtener estadísticas del bot Aegis"""
    try:
        trader = get_aegis_trader()
        stats = await trader.get_bot_statistics(
            user_id=user["user_id"],
            bot_id=bot_id
        )
        return stats
    except Exception as e:
        logger.error(f"Error fetching Aegis stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/aegis/train")
async def train_aegis_model(
    exchange_id: str,
    symbol: str = "BTC/USDT",
    timeframes: Optional[List[str]] = None,
    algorithm: str = "PPO",
    user: dict = Depends(get_current_user)
):
    """
    Entrenar modelo Aegis con datos históricos
    
    Args:
        exchange_id: Exchange a usar
        symbol: Par de trading
        timeframes: Lista de timeframes (default: 1m, 5m, 15m, 30m, 1h, 2h, 4h)
        algorithm: Algoritmo RL (PPO, A2C, DQN)
    """
    # Solo admin puede entrenar modelos
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Only admins can train models")
    
    # Get exchange credentials
    key_doc = await db.exchange_api_keys.find_one({
        "user_id": user["user_id"],
        "exchange_id": exchange_id
    }, {"_id": 0})
    
    if not key_doc:
        raise HTTPException(status_code=404, detail="Exchange not connected")
    
    try:
        # Initialize exchange
        exchange = await exchange_service.initialize_exchange(
            exchange_id,
            key_doc["api_key"],
            decrypt_data(key_doc["api_secret_encrypted"]),
            decrypt_data(key_doc["api_passphrase_encrypted"]) if key_doc.get("api_passphrase_encrypted") else None,
            key_doc.get("testnet", False)
        )
        
        # Get trainer
        trainer = get_aegis_trainer()
        
        # Train
        if timeframes is None:
            timeframes = ['1m', '5m', '15m', '30m', '1h', '2h', '4h']
        
        results = await trainer.train_multiple_timeframes(
            exchange, exchange_id, symbol, timeframes, algorithm
        )
        
        return {
            "status": "success",
            "message": f"Training completed for {len(results)} timeframes",
            "results": results
        }
        
    except Exception as e:
        logger.error(f"Error training model: {e}")
        raise HTTPException(status_code=500, detail=str(e))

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

@api_router.post("/clawdbot/analyze-market")
async def clawdbot_analyze_market(
    symbol: str,
    timeframe: str = "1h",
    exchange_id: str = "binance",
    user: dict = Depends(get_current_user)
):
    """
    ClawdBot analiza el mercado en tiempo real y da recomendación
    con razonamiento profundo
    """
    # Get exchange credentials
    key_doc = await db.exchange_api_keys.find_one({
        "user_id": user["user_id"],
        "exchange_id": exchange_id
    }, {"_id": 0})
    
    if not key_doc:
        raise HTTPException(status_code=404, detail="Exchange not connected. Please connect an exchange first.")
    
    try:
        # Initialize exchange
        exchange = await exchange_service.initialize_exchange(
            exchange_id,
            key_doc["api_key"],
            decrypt_data(key_doc["api_secret_encrypted"]),
            decrypt_data(key_doc["api_passphrase_encrypted"]) if key_doc.get("api_passphrase_encrypted") else None,
            key_doc.get("testnet", False)
        )
        
        # Get OHLCV data
        ohlcv = await exchange_service.get_ohlcv(exchange, symbol, timeframe, limit=200)
        
        # Get ClawdBot analysis
        analysis = await clawdbot.analyze_market_and_recommend(
            ohlcv, symbol, timeframe, user["user_id"]
        )
        
        return {
            "symbol": symbol,
            "timeframe": timeframe,
            "exchange": exchange_id,
            "analysis": analysis,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error in ClawdBot market analysis: {e}")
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
