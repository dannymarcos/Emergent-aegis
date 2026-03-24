from fastapi import FastAPI, APIRouter, HTTPException, Depends, Request, Response
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import importlib.util
import os
import logging
from pathlib import Path
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List, Optional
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
from aegisia.brain import AegisIABrain
from aegis_ai.pipeline import AegisKnowledgePipeline
from aegis_ai.worker import AegisWorker
from aegis_ai.cost_model import get_exchange_costs
from bots.bot_executor import BotExecutor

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
aegis_ai = AegisIABrain(db, exchange_service, market_service, arbitrage_service)
aegis_pipeline = AegisKnowledgePipeline(db, exchange_service)
aegis_worker = AegisWorker(db, aegis_pipeline)
bot_executor = BotExecutor()

RUNTIME_DEPENDENCIES = ["motor", "ccxt", "cryptography", "numpy"]
DEFAULT_ADMIN_EMAIL = "dannyriveralloret@gmail.com"
DEFAULT_ADMIN_PASSWORD = "admin@aegisia"


def _runtime_dependency_status() -> Dict[str, Any]:
    status = {}
    for module_name in RUNTIME_DEPENDENCIES:
        status[module_name] = importlib.util.find_spec(module_name) is not None
    missing = [name for name, installed in status.items() if not installed]
    return {
        "dependencies": status,
        "missing": missing,
        "all_installed": len(missing) == 0,
    }


async def _ensure_default_admin_user():
    """
    Seed/update the default admin account requested for panel access.
    """
    existing = await db.users.find_one({"email": DEFAULT_ADMIN_EMAIL}, {"_id": 0})
    admin_hash = pwd_context.hash(DEFAULT_ADMIN_PASSWORD)
    timestamp = datetime.now(timezone.utc).isoformat()
    if not existing:
        await db.users.insert_one({
            "user_id": f"user_{uuid.uuid4().hex[:12]}",
            "email": DEFAULT_ADMIN_EMAIL,
            "name": "AegisIA Admin",
            "password_hash": admin_hash,
            "picture": None,
            "role": "admin",
            "kyc_status": "verified",
            "account_status": "active",
            "referral_code": _generate_referral_code("AegisIAAdmin"),
            "referred_by_code": None,
            "payout_wallet_address": None,
            "referral_wallet_address": None,
            "platform_commissions_paid_usd": 0.0,
            "referral_earnings_usd": 0.0,
            "referral_conversions": 0,
            "created_at": timestamp,
        })
    else:
        await db.users.update_one(
            {"email": DEFAULT_ADMIN_EMAIL},
            {"$set": {
                "password_hash": admin_hash,
                "role": "admin",
                "account_status": "active",
                "kyc_status": "verified",
                "name": existing.get("name") or "AegisIA Admin",
            }},
        )

# Create the main app
app = FastAPI(title="ProTrade Terminal API")
api_router = APIRouter(prefix="/api")

@app.on_event("startup")
async def startup_app():
    await _ensure_default_admin_user()
    await aegis_ai.load_knowledge()
    await aegis_pipeline.ingest_local_knowledge()
    await aegis_pipeline.validate_local_knowledge()
    await aegis_worker.start()
    runtime = _runtime_dependency_status()
    if not runtime["all_installed"]:
        logger.warning(f"Missing runtime dependencies for production validation: {runtime['missing']}")

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

BILLING_CONFIG_DEFAULTS = {
    "type": "billing_config",
    "commission_enabled": True,
    "platform_commission_pct": 20.0,
    "referral_share_pct": 5.0,
    "platform_wallet_address": "",
    "referral_base_url": os.getenv("FRONTEND_URL", "http://localhost:3000"),
    "updated_at": None,
}


def _generate_referral_code(seed: str) -> str:
    clean = "".join(ch for ch in seed.upper() if ch.isalnum())[:6] or "AEGIS"
    return f"{clean}{uuid.uuid4().hex[:6].upper()}"


async def _get_billing_config() -> Dict[str, Any]:
    config = await db.system_config.find_one({"type": "billing_config"}, {"_id": 0})
    if not config:
        config = {**BILLING_CONFIG_DEFAULTS, "updated_at": datetime.now(timezone.utc).isoformat()}
        await db.system_config.insert_one(config)
    else:
        merged = {**BILLING_CONFIG_DEFAULTS, **config}
        if merged != config:
            await db.system_config.update_one({"type": "billing_config"}, {"$set": merged}, upsert=True)
        config = merged
    return config


def _build_referral_link(referral_code: str, config: Dict[str, Any]) -> str:
    base_url = (config.get("referral_base_url") or BILLING_CONFIG_DEFAULTS["referral_base_url"]).rstrip("/")
    return f"{base_url}/register?ref={referral_code}"


def _bucket_periods(trades: List[Dict[str, Any]], fmt: str) -> List[Dict[str, Any]]:
    buckets: Dict[str, Dict[str, Any]] = {}
    for trade in trades:
        created_at = trade.get("created_at")
        if not created_at:
            continue
        try:
            dt = datetime.fromisoformat(created_at)
        except Exception:
            continue
        key = dt.strftime(fmt)
        bucket = buckets.setdefault(key, {
            "period": key,
            "profit_loss_usd": 0.0,
            "operations": 0,
            "winning_operations": 0,
            "losing_operations": 0,
        })
        pnl = float(trade.get("profit_loss_usd") or 0.0)
        bucket["profit_loss_usd"] += pnl
        bucket["operations"] += 1
        if pnl > 0:
            bucket["winning_operations"] += 1
        elif pnl < 0:
            bucket["losing_operations"] += 1
    return [
        {
            **value,
            "profit_loss_usd": round(value["profit_loss_usd"], 2),
        }
        for _, value in sorted(buckets.items(), key=lambda item: item[0])
    ]


def _build_trade_analytics(trades: List[Dict[str, Any]], commission_docs: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    total_profit = round(sum(float(t.get("profit_loss_usd") or 0.0) for t in trades), 2)
    winning = [t for t in trades if float(t.get("profit_loss_usd") or 0.0) > 0]
    losing = [t for t in trades if float(t.get("profit_loss_usd") or 0.0) < 0]
    commission_docs = commission_docs or []
    commission_total = round(sum(float(item.get("commission_amount_usd") or 0.0) for item in commission_docs), 2)
    referral_total = round(sum(float(item.get("referral_amount_usd") or 0.0) for item in commission_docs), 2)
    return {
        "summary": {
            "total_operations": len(trades),
            "winning_operations": len(winning),
            "losing_operations": len(losing),
            "win_rate": round((len(winning) / len(trades)) * 100, 2) if trades else 0.0,
            "total_profit_usd": total_profit,
            "average_profit_usd": round(total_profit / len(trades), 2) if trades else 0.0,
            "best_trade_usd": round(max((float(t.get("profit_loss_usd") or 0.0) for t in trades), default=0.0), 2),
            "worst_trade_usd": round(min((float(t.get("profit_loss_usd") or 0.0) for t in trades), default=0.0), 2),
            "platform_commissions_usd": commission_total,
            "referral_rewards_usd": referral_total,
        },
        "daily": _bucket_periods(trades, "%Y-%m-%d"),
        "monthly": _bucket_periods(trades, "%Y-%m"),
        "yearly": _bucket_periods(trades, "%Y"),
    }


async def _apply_profit_sharing(trade_doc: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    profit = float(trade_doc.get("profit_loss_usd") or 0.0)
    if profit <= 0:
        return None

    existing = await db.profit_shares.find_one({"trade_id": trade_doc["trade_id"]}, {"_id": 0})
    if existing:
        return existing

    config = await _get_billing_config()
    if not config.get("commission_enabled", True):
        return None

    commission_amount = round(profit * (float(config.get("platform_commission_pct", 20.0)) / 100), 2)
    referral_amount = 0.0
    referred_by_user_id = None
    referrer_wallet = None

    user_doc = await db.users.find_one({"user_id": trade_doc["user_id"]}, {"_id": 0})
    if user_doc and user_doc.get("referred_by_code"):
        referrer = await db.users.find_one({"referral_code": user_doc["referred_by_code"]}, {"_id": 0})
        if referrer:
            referred_by_user_id = referrer["user_id"]
            referrer_wallet = referrer.get("referral_wallet_address") or referrer.get("payout_wallet_address")
            referral_amount = round(commission_amount * (float(config.get("referral_share_pct", 5.0)) / 100), 2)
            await db.users.update_one(
                {"user_id": referrer["user_id"]},
                {"$inc": {"referral_earnings_usd": referral_amount, "referral_conversions": 1 if not user_doc.get("referral_reward_activated") else 0}},
            )
            if not user_doc.get("referral_reward_activated"):
                await db.users.update_one({"user_id": user_doc["user_id"]}, {"$set": {"referral_reward_activated": True}})

    platform_amount = round(max(commission_amount - referral_amount, 0.0), 2)
    share_doc = {
        "trade_id": trade_doc["trade_id"],
        "user_id": trade_doc["user_id"],
        "bot_id": trade_doc.get("bot_id"),
        "gross_profit_usd": round(profit, 2),
        "commission_amount_usd": commission_amount,
        "platform_amount_usd": platform_amount,
        "referral_amount_usd": referral_amount,
        "referred_by_user_id": referred_by_user_id,
        "platform_wallet_address": config.get("platform_wallet_address", ""),
        "referrer_wallet_address": referrer_wallet,
        "status": "pending_settlement",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.profit_shares.insert_one(share_doc)
    await db.users.update_one(
        {"user_id": trade_doc["user_id"]},
        {"$inc": {"platform_commissions_paid_usd": commission_amount}},
    )
    return share_doc



async def _execute_copy_trading_for_trade(trade_doc: Dict[str, Any]) -> Dict[str, Any]:
    """Mirror leader trades into follower accounts using allocation + multiplier limits."""
    if not trade_doc.get("user_id"):
        return {"mirrored": 0, "failed": 0}

    links = await db.copy_trading_links.find(
        {
            "provider_user_id": trade_doc["user_id"],
            "active": True,
        },
        {"_id": 0}
    ).to_list(500)

    mirrored = 0
    failed = 0

    for link in links:
        follower_user_id = link.get("follower_user_id")
        follower_exchange_id = link.get("exchange_id")
        if not follower_user_id or not follower_exchange_id:
            failed += 1
            continue

        key_doc = await db.exchange_api_keys.find_one({
            "user_id": follower_user_id,
            "exchange_id": follower_exchange_id,
            "is_connected": True,
        }, {"_id": 0})
        if not key_doc:
            failed += 1
            continue

        allocation_pct = float(link.get("allocation_pct") or 0)
        multiplier = float(link.get("multiplier") or 1)
        max_trade_usd = link.get("max_trade_usd")

        base_amount = float(trade_doc.get("amount") or 0)
        leader_price = float(trade_doc.get("price") or 0)
        if base_amount <= 0:
            failed += 1
            continue

        target_amount = base_amount * multiplier
        if max_trade_usd and leader_price > 0:
            max_amount_by_usd = float(max_trade_usd) / leader_price
            target_amount = min(target_amount, max_amount_by_usd)

        if allocation_pct > 0:
            target_amount *= (allocation_pct / 100.0)

        if target_amount <= 0:
            failed += 1
            continue

        follower_trade_doc = {
            "trade_id": f"trade_{uuid.uuid4().hex[:12]}",
            "user_id": follower_user_id,
            "bot_id": None,
            "exchange_id": follower_exchange_id,
            "symbol": trade_doc.get("symbol"),
            "order_type": trade_doc.get("order_type", "market"),
            "side": trade_doc.get("side"),
            "market_type": trade_doc.get("market_type", "spot"),
            "amount": round(target_amount, 10),
            "price": trade_doc.get("price"),
            "leverage": trade_doc.get("leverage", 1),
            "status": "mirrored_pending_execution",
            "order_id": None,
            "profit_loss_usd": None,
            "copy_trading": {
                "mirrored": True,
                "provider_user_id": trade_doc["user_id"],
                "provider_trade_id": trade_doc.get("trade_id"),
                "allocation_pct": allocation_pct,
                "multiplier": multiplier,
                "max_trade_usd": max_trade_usd,
            },
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

        try:
            exchange = await exchange_service.initialize_exchange(
                follower_exchange_id,
                key_doc["api_key"],
                decrypt_data(key_doc["api_secret_encrypted"]),
                decrypt_data(key_doc["api_passphrase_encrypted"]) if key_doc.get("api_passphrase_encrypted") else None,
                key_doc.get("testnet", False),
            )
            order = await exchange_service.create_order(
                exchange=exchange,
                symbol=follower_trade_doc["symbol"],
                order_type=follower_trade_doc["order_type"],
                side=follower_trade_doc["side"],
                amount=follower_trade_doc["amount"],
                price=follower_trade_doc["price"],
                market_type=follower_trade_doc["market_type"],
                leverage=int(follower_trade_doc.get("leverage") or 1),
            )
            follower_trade_doc["status"] = order.get("status", "open")
            follower_trade_doc["order_id"] = order.get("id")
            follower_trade_doc["price"] = order.get("price", follower_trade_doc["price"])
            mirrored += 1
        except Exception as exc:
            follower_trade_doc["status"] = "mirror_execution_error"
            follower_trade_doc["error"] = str(exc)
            failed += 1

        await db.trades.insert_one(follower_trade_doc)

    return {"mirrored": mirrored, "failed": failed}


# ==================== AUTH ENDPOINTS ====================

@api_router.post("/auth/register")
async def register(user_data: UserCreate):
    """Register new user with email and password"""
    if user_data.email.lower() == DEFAULT_ADMIN_EMAIL.lower():
        raise HTTPException(status_code=403, detail="Admin account email is reserved")
    # Check if user exists
    existing = await db.users.find_one({"email": user_data.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create user
    user_id = f"user_{uuid.uuid4().hex[:12]}"
    hashed_password = pwd_context.hash(user_data.password)
    referral_code = _generate_referral_code(user_data.name or user_data.email)
    referred_by_code = None
    if user_data.referral_code:
        referring_user = await db.users.find_one({"referral_code": user_data.referral_code}, {"_id": 0, "user_id": 1})
        if referring_user:
            referred_by_code = user_data.referral_code
    
    user_doc = {
        "user_id": user_id,
        "email": user_data.email,
        "name": user_data.name,
        "password_hash": hashed_password,
        "picture": None,
        "role": "user",
        "kyc_status": "pending",
        "account_status": "pending",
        "referral_code": referral_code,
        "referred_by_code": referred_by_code,
        "payout_wallet_address": None,
        "referral_wallet_address": None,
        "platform_commissions_paid_usd": 0.0,
        "referral_earnings_usd": 0.0,
        "referral_conversions": 0,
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
        "referral_code": referral_code,
        "referred_by_code": referred_by_code,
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
    if credentials.email.lower() == DEFAULT_ADMIN_EMAIL.lower():
        if credentials.password != DEFAULT_ADMIN_PASSWORD:
            raise HTTPException(status_code=401, detail="Invalid admin credentials")
        if not user_doc:
            await _ensure_default_admin_user()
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
        referral_code = _generate_referral_code(data["name"] or data["email"])
        user_doc = {
            "user_id": user_id,
            "email": data["email"],
            "name": data["name"],
            "picture": data.get("picture"),
            "kyc_status": "pending",
            "role": "user",
            "account_status": "pending",
            "referral_code": referral_code,
            "referred_by_code": None,
            "payout_wallet_address": None,
            "referral_wallet_address": None,
            "platform_commissions_paid_usd": 0.0,
            "referral_earnings_usd": 0.0,
            "referral_conversions": 0,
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


@api_router.get("/profile/billing")
async def get_billing_profile(user: dict = Depends(get_current_user)):
    user_doc = await db.users.find_one({"user_id": user["user_id"]}, {"_id": 0})
    if not user_doc:
        raise HTTPException(status_code=404, detail="User not found")
    billing_config = await _get_billing_config()
    referral_count = await db.users.count_documents({"referred_by_code": user_doc.get("referral_code")})
    commission_docs = await db.profit_shares.find({"user_id": user["user_id"]}, {"_id": 0}).sort("created_at", -1).limit(50).to_list(50)
    referral_docs = await db.profit_shares.find({"referred_by_user_id": user["user_id"]}, {"_id": 0}).sort("created_at", -1).limit(50).to_list(50)
    return {
        "profile": {
            "user_id": user_doc["user_id"],
            "referral_code": user_doc.get("referral_code"),
            "referral_link": _build_referral_link(user_doc.get("referral_code"), billing_config) if user_doc.get("referral_code") else None,
            "referred_by_code": user_doc.get("referred_by_code"),
            "payout_wallet_address": user_doc.get("payout_wallet_address"),
            "referral_wallet_address": user_doc.get("referral_wallet_address"),
            "platform_commissions_paid_usd": round(float(user_doc.get("platform_commissions_paid_usd") or 0.0), 2),
            "referral_earnings_usd": round(float(user_doc.get("referral_earnings_usd") or 0.0), 2),
            "referral_conversions": referral_count,
            "platform_wallet_address": billing_config.get("platform_wallet_address"),
            "commission_enabled": billing_config.get("commission_enabled", True),
            "platform_commission_pct": billing_config.get("platform_commission_pct", 20.0),
            "referral_share_pct": billing_config.get("referral_share_pct", 5.0),
        },
        "recent_commissions": commission_docs,
        "recent_referrals": referral_docs,
    }


@api_router.put("/profile/billing")
async def update_billing_profile(
    payload: UserBillingProfileUpdate,
    user: dict = Depends(get_current_user)
):
    update_data = {k: v for k, v in payload.model_dump().items() if v is not None}
    if not update_data:
        raise HTTPException(status_code=400, detail="No changes provided")
    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    await db.users.update_one({"user_id": user["user_id"]}, {"$set": update_data})
    return await get_billing_profile(user)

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
        capabilities = exchange_service.get_capabilities(exchange)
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
        "capabilities": capabilities,
        "last_tested": datetime.now(timezone.utc).isoformat(),
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.exchange_api_keys.insert_one(key_doc)
    
    return {
        "key_id": key_id,
        "exchange_id": key_data.exchange_id,
        "is_connected": is_connected,
        "capabilities": capabilities,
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
        
        totals = balance.get('total', {}) or {}
        free = balance.get('free', {}) or {}
        used = balance.get('used', {}) or {}
        stable_total = sum(float(totals.get(asset, 0) or 0) for asset in ['USDT', 'USD', 'USDC', 'BUSD'])
        
        return {
            "exchange_id": exchange_id,
            "total_balance_usd": round(stable_total, 2),
            "balances": totals,
            "free_balances": free,
            "used_balances": used,
            "capabilities": key_doc.get("capabilities", {}),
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

async def _get_user_exchange_key(user_id: str, exchange_id: str) -> Dict:
    key_doc = await db.exchange_api_keys.find_one({
        "user_id": user_id,
        "exchange_id": exchange_id
    }, {"_id": 0})
    if not key_doc:
        raise HTTPException(status_code=400, detail="Exchange not connected")
    return key_doc


async def _initialize_user_exchange(key_doc: Dict):
    return await exchange_service.initialize_exchange(
        key_doc["exchange_id"],
        key_doc["api_key"],
        decrypt_data(key_doc["api_secret_encrypted"]),
        decrypt_data(key_doc["api_passphrase_encrypted"]) if key_doc.get("api_passphrase_encrypted") else None,
        key_doc.get("testnet", False)
    )


def _serialize_bot(bot_doc: Dict) -> Dict:
    bot = dict(bot_doc)
    bot.pop("_id", None)
    return bot


def _merge_strategy_params(bot_doc: Dict) -> Dict:
    params = dict(bot_doc.get("strategy_params") or {})
    params.update({
        "capital_usd": float(bot_doc.get("capital_usd") or params.get("capital_usd") or 0.0),
        "timeframe": bot_doc.get("timeframe") or params.get("timeframe") or "1h",
        "history_limit": int(bot_doc.get("history_limit") or params.get("history_limit") or 120),
    })
    return params


def _calculate_bot_pnl(bot_doc: Dict, current_price: float) -> Dict:
    initial_price = float(bot_doc.get("initial_price") or 0.0)
    capital_usd = float(bot_doc.get("capital_usd") or 0.0)
    leverage = int(bot_doc.get("leverage") or 1)
    last_signal = (bot_doc.get("last_signal") or "hold").lower()

    if not initial_price or not current_price or not capital_usd:
        return {"profit_loss_pct": 0.0, "profit_loss_usd": 0.0}

    if last_signal == "sell" and bot_doc.get("market_type") == "futures":
        pnl_pct = ((initial_price - current_price) / initial_price) * leverage * 100
    else:
        pnl_pct = ((current_price - initial_price) / initial_price) * 100

    pnl_usd = capital_usd * (pnl_pct / 100)
    return {
        "profit_loss_pct": round(pnl_pct, 2),
        "profit_loss_usd": round(pnl_usd, 2),
    }


async def _run_bot_cycle(bot_doc: Dict, user_id: str, session_token: str = "system") -> Dict:
    key_doc = await _get_user_exchange_key(user_id, bot_doc["exchange_id"])
    exchange = await _initialize_user_exchange(key_doc)
    timeframe = bot_doc.get("timeframe") or "1h"
    history_limit = int(bot_doc.get("history_limit") or 120)
    ticker = await exchange_service.get_ticker(exchange, bot_doc["symbol"])
    ohlcv = await exchange_service.get_ohlcv(exchange, bot_doc["symbol"], timeframe=timeframe, limit=history_limit)
    learned_doc = await db.bot_learned_params.find_one(
        {
            "user_id": user_id,
            "exchange_id": bot_doc["exchange_id"],
            "symbol": bot_doc["symbol"],
            "timeframe": timeframe,
        },
        {"_id": 0},
    )
    learned_params = (learned_doc or {}).get("best_params", {})

    signal = await bot_executor.execute_bot(
        bot_id=bot_doc["bot_template_id"],
        user_id=user_id,
        exchange_id=bot_doc["exchange_id"],
        symbol=bot_doc["symbol"],
        market_type=bot_doc["market_type"],
        leverage=int(bot_doc.get("leverage") or 1),
        session_token=session_token,
        bot_params=_merge_strategy_params(bot_doc),
        ticker=ticker,
        ohlcv=ohlcv,
        learned_params=learned_params,
    )
    if not signal:
        raise HTTPException(status_code=500, detail="Bot signal generation failed")

    current_price = float(signal.get("price") or ticker.get("last") or 0.0)
    initial_price = float(bot_doc.get("initial_price") or current_price or 0.0)
    pnl = _calculate_bot_pnl({**bot_doc, "initial_price": initial_price, "last_signal": signal["action"]}, current_price)

    update_fields = {
        "status": "running",
        "initial_price": initial_price,
        "current_price": current_price,
        "last_signal": signal["action"],
        "last_signal_confidence": signal.get("confidence"),
        "last_signal_reason": signal.get("reason"),
        "last_signal_at": datetime.now(timezone.utc).isoformat(),
        "last_order_amount": signal.get("amount"),
        "history_points": signal.get("history_points", len(ohlcv)),
        "profit_loss_pct": pnl["profit_loss_pct"],
        "total_profit_usd": pnl["profit_loss_usd"],
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }

    trade_doc = None
    order_error = None
    executable_sell = signal["action"] == "sell" and bot_doc["market_type"] == "futures"
    executable_buy = signal["action"] == "buy"
    should_execute_order = (executable_buy or executable_sell) and float(signal.get("amount") or 0) > 0
    previous_signal = (bot_doc.get("last_signal") or "").lower()
    if should_execute_order and signal["action"] != previous_signal:
        try:
            order = await exchange_service.create_order(
                exchange,
                bot_doc["symbol"],
                signal.get("order_type", "market"),
                signal["action"],
                float(signal["amount"]),
                current_price,
                bot_doc["market_type"],
                int(bot_doc.get("leverage") or 1),
            )
        except Exception as exc:
            order = {"status": "rejected"}
            order_error = str(exc)
        trade_doc = {
            "trade_id": f"trade_{uuid.uuid4().hex[:12]}",
            "user_id": user_id,
            "bot_id": bot_doc["bot_id"],
            "exchange_id": bot_doc["exchange_id"],
            "symbol": bot_doc["symbol"],
            "order_type": signal.get("order_type", "market"),
            "side": signal["action"],
            "market_type": bot_doc["market_type"],
            "amount": float(signal["amount"]),
            "capital_usd": float(bot_doc.get("capital_usd") or 0.0),
            "price": float(order.get("price") or current_price),
            "leverage": int(bot_doc.get("leverage") or 1),
            "status": order.get("status", "open"),
            "order_id": order.get("id"),
            "profit_loss_usd": pnl["profit_loss_usd"],
            "profit_loss_pct": pnl["profit_loss_pct"],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "order_error": order_error,
        }
        await db.trades.insert_one(trade_doc)
        await _apply_profit_sharing(trade_doc)
        historical_trades = await db.trades.count_documents({"bot_id": bot_doc["bot_id"]})
        profitable_trades = await db.trades.count_documents({"bot_id": bot_doc["bot_id"], "profit_loss_usd": {"$gt": 0}})
        update_fields.update({
            "total_trades": historical_trades,
            "win_rate": round((profitable_trades / historical_trades) * 100, 2) if historical_trades else 0.0,
            "last_order_id": order.get("id"),
            "last_order_status": order.get("status", "open"),
            "last_executed_action": signal["action"],
            "last_order_error": order_error,
        })

    await db.bot_runtime_events.insert_one({
        "bot_id": bot_doc["bot_id"],
        "user_id": user_id,
        "exchange_id": bot_doc["exchange_id"],
        "symbol": bot_doc["symbol"],
        "market_type": bot_doc["market_type"],
        "timeframe": timeframe,
        "history_limit": history_limit,
        "signal": signal,
        "initial_price": initial_price,
        "current_price": current_price,
        "profit_loss_pct": pnl["profit_loss_pct"],
        "profit_loss_usd": pnl["profit_loss_usd"],
        "created_at": datetime.now(timezone.utc).isoformat(),
    })

    await db.bots.update_one({"bot_id": bot_doc["bot_id"]}, {"$set": update_fields})
    updated_bot = await db.bots.find_one({"bot_id": bot_doc["bot_id"]}, {"_id": 0})
    return {
        "bot": updated_bot,
        "signal": signal,
        "learned_model": learned_doc or {},
        "trade": trade_doc,
        "market_snapshot": {
            "symbol": bot_doc["symbol"],
            "exchange_id": bot_doc["exchange_id"],
            "market_type": bot_doc["market_type"],
            "timeframe": timeframe,
            "history_points": len(ohlcv),
            "initial_price": initial_price,
            "current_price": current_price,
            "profit_loss_pct": pnl["profit_loss_pct"],
            "profit_loss_usd": pnl["profit_loss_usd"],
        }
    }


@api_router.get("/bots/available")
async def get_available_bots():
    """Get list of available bot templates"""
    return {"bots": bot_executor.get_available_bots()}


@api_router.get("/bots/catalog")
async def get_bot_catalog():
    """Get full bot catalog with metadata and runtime availability"""
    return {"bots": bot_executor.get_bot_catalog()}


@api_router.post("/bots", response_model=dict)
async def create_bot(bot_data: BotCreate, user: dict = Depends(get_current_user)):
    """Create trading bot with user-defined capital, symbol and historical window."""
    bot_count = await db.bots.count_documents({"user_id": user["user_id"]})
    if bot_count >= 20:
        raise HTTPException(status_code=400, detail="Maximum 20 bots allowed per user")

    await _get_user_exchange_key(user["user_id"], bot_data.exchange_id)

    bot_id = f"bot_{uuid.uuid4().hex[:12]}"
    strategy_params = dict(bot_data.strategy_params or {})
    strategy_params.update({
        "capital_usd": bot_data.capital_usd,
        "timeframe": bot_data.timeframe,
        "history_limit": bot_data.history_limit,
    })
    bot_doc = {
        "bot_id": bot_id,
        "user_id": user["user_id"],
        "name": bot_data.name,
        "bot_template_id": bot_data.bot_template_id,
        "exchange_id": bot_data.exchange_id,
        "market_type": bot_data.market_type.value if hasattr(bot_data.market_type, "value") else str(bot_data.market_type),
        "symbol": bot_data.symbol,
        "leverage": bot_data.leverage or 1,
        "capital_usd": bot_data.capital_usd,
        "timeframe": bot_data.timeframe,
        "history_limit": bot_data.history_limit,
        "status": "stopped",
        "strategy_params": strategy_params,
        "last_signal": "hold",
        "last_signal_confidence": 0.0,
        "last_signal_reason": "Pendiente de inicio.",
        "initial_price": None,
        "current_price": None,
        "last_order_amount": 0.0,
        "profit_loss_pct": 0.0,
        "total_profit_usd": 0.0,
        "total_trades": 0,
        "win_rate": 0.0,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }

    await db.bots.insert_one(bot_doc)
    return {
        "bot_id": bot_id,
        "message": "Bot created successfully",
        "bot": _serialize_bot(bot_doc),
    }


@api_router.get("/bots")
async def get_bots(user: dict = Depends(get_current_user)):
    bots = await db.bots.find({"user_id": user["user_id"]}, {"_id": 0}).to_list(100)
    return {"bots": bots}


@api_router.get("/bots/{bot_id}")
async def get_bot(bot_id: str, user: dict = Depends(get_current_user)):
    bot = await db.bots.find_one({"bot_id": bot_id, "user_id": user["user_id"]}, {"_id": 0})
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")
    return bot


@api_router.get("/bots/{bot_id}/history")
async def get_bot_history(bot_id: str, user: dict = Depends(get_current_user), limit: int = 30):
    bot = await db.bots.find_one({"bot_id": bot_id, "user_id": user["user_id"]}, {"_id": 0})
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")
    events = await db.bot_runtime_events.find({"bot_id": bot_id}, {"_id": 0}).sort("created_at", -1).limit(limit).to_list(limit)
    trades = await db.trades.find({"bot_id": bot_id}, {"_id": 0}).sort("created_at", -1).limit(limit).to_list(limit)
    return {"bot": bot, "events": events, "trades": trades}


@api_router.patch("/bots/{bot_id}")
async def update_bot(bot_id: str, bot_update: BotUpdate, user: dict = Depends(get_current_user)):
    update_data = {k: v for k, v in bot_update.model_dump().items() if v is not None}
    if "market_type" in update_data and hasattr(update_data["market_type"], "value"):
        update_data["market_type"] = update_data["market_type"].value
    if any(key in update_data for key in ["capital_usd", "timeframe", "history_limit"]):
        current_bot = await db.bots.find_one({"bot_id": bot_id, "user_id": user["user_id"]}, {"_id": 0})
        if not current_bot:
            raise HTTPException(status_code=404, detail="Bot not found")
        strategy_params = dict(current_bot.get("strategy_params") or {})
        for key in ["capital_usd", "timeframe", "history_limit"]:
            if key in update_data:
                strategy_params[key] = update_data[key]
        update_data["strategy_params"] = strategy_params if "strategy_params" not in update_data else update_data["strategy_params"]
    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()

    result = await db.bots.update_one({"bot_id": bot_id, "user_id": user["user_id"]}, {"$set": update_data})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Bot not found")
    return {"message": "Bot updated"}


@api_router.post("/bots/{bot_id}/start")
async def start_bot(bot_id: str, user: dict = Depends(get_current_user)):
    bot = await db.bots.find_one({"bot_id": bot_id, "user_id": user["user_id"]}, {"_id": 0})
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")

    start_time = datetime.now(timezone.utc).isoformat()
    await db.bots.update_one({"bot_id": bot_id}, {"$set": {"status": "running", "started_at": start_time, "updated_at": start_time}})
    bot = await db.bots.find_one({"bot_id": bot_id, "user_id": user["user_id"]}, {"_id": 0})
    result = await _run_bot_cycle(bot, user["user_id"], user.get("session_token", "manual"))
    return {"message": "Bot started", "status": "running", **result}


@api_router.post("/bots/{bot_id}/run-cycle")
async def run_bot_cycle(bot_id: str, user: dict = Depends(get_current_user)):
    bot = await db.bots.find_one({"bot_id": bot_id, "user_id": user["user_id"]}, {"_id": 0})
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")
    if bot.get("status") != "running":
        raise HTTPException(status_code=400, detail="Bot must be running before executing a cycle")
    return await _run_bot_cycle(bot, user["user_id"], user.get("session_token", "manual"))


@api_router.post("/bots/{bot_id}/stop")
async def stop_bot(bot_id: str, user: dict = Depends(get_current_user)):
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
    result = await db.bots.delete_one({"bot_id": bot_id, "user_id": user["user_id"]})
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
        copy_result = await _execute_copy_trading_for_trade(trade_doc)
        
        return {
            "trade_id": trade_id,
            "order": order,
            "copy_trading": copy_result,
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
    trades = await db.trades.find({"user_id": user["user_id"]}, {"_id": 0}).to_list(5000)
    commissions = await db.profit_shares.find({"user_id": user["user_id"]}, {"_id": 0}).to_list(5000)
    analytics = _build_trade_analytics(trades, commissions)
    return {
        "total_trades": analytics["summary"]["total_operations"],
        "total_profit_usd": analytics["summary"]["total_profit_usd"],
        "win_rate": analytics["summary"]["win_rate"],
        "winning_trades": analytics["summary"]["winning_operations"],
        "losing_trades": analytics["summary"]["losing_operations"],
        "platform_commissions_usd": analytics["summary"]["platform_commissions_usd"],
        "referral_rewards_usd": analytics["summary"]["referral_rewards_usd"],
        "daily": analytics["daily"],
        "monthly": analytics["monthly"],
        "yearly": analytics["yearly"],
    }

# ==================== ARBITRAGE ENDPOINTS ====================

@api_router.get("/arbitrage/opportunities")
async def get_arbitrage_opportunities(
    user: dict = Depends(get_current_user),
    symbols: Optional[str] = None,
    trading_fee_pct: float = 0.1,
    transfer_fee_pct: float = 0.05,
    slippage_pct: float = 0.05,
    min_spread_pct: float = 0.5,
):
    """Find net arbitrage opportunities using fee/slippage-adjusted ROI."""
    symbol_list = [s.strip().upper() for s in (symbols or "").split(",") if s.strip()] or None
    opportunities = await arbitrage_service.find_arbitrage_opportunities(
        db,
        user["user_id"],
        symbols=symbol_list,
        trading_fee_pct=trading_fee_pct,
        transfer_fee_pct=transfer_fee_pct,
        slippage_pct=slippage_pct,
        min_spread_pct=min_spread_pct,
    )
    return {
        "opportunities": opportunities,
        "assumptions": {
            "symbols": symbol_list,
            "trading_fee_pct": trading_fee_pct,
            "transfer_fee_pct": transfer_fee_pct,
            "slippage_pct": slippage_pct,
            "min_spread_pct": min_spread_pct,
        }
    }


@api_router.get("/arbitrage/how-it-works")
async def arbitrage_how_it_works(user: dict = Depends(get_current_user)):
    """Explain the arbitrage execution logic used by the platform."""
    return {
        "name": "cross_exchange_spatial_arbitrage",
        "steps": [
            "Fetch ticker and orderbook from each connected exchange for every symbol.",
            "Select cheapest exchange as buy side and most expensive exchange as sell side.",
            "Estimate gross spread = ((sell-buy)/buy)*100.",
            "Estimate costs = 2*trading_fee + transfer_fee + slippage.",
            "Compute net ROI = gross spread - costs and keep only positive opportunities.",
            "Estimate executable size using top 5 orderbook levels on both exchanges.",
            "Execute buy -> transfer base asset -> sell, then reconcile actual ROI."
        ],
        "risk_controls": [
            "Minimum spread threshold (min_spread_pct).",
            "Fee/slippage assumptions configurable per request.",
            "Depth-aware executable size estimate.",
            "Transfer latency and network status must be monitored before execution."
        ]
    }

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

# ==================== COPY TRADING ENDPOINTS ====================

@api_router.post("/copy-trading/providers")
async def upsert_copy_trading_provider(payload: CopyTradingProviderCreate, user: dict = Depends(get_current_user)):
    provider_doc = {
        "provider_user_id": user["user_id"],
        "nickname": payload.nickname,
        "description": payload.description,
        "risk_level": payload.risk_level,
        "default_multiplier": payload.default_multiplier,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.copy_trading_providers.update_one(
        {"provider_user_id": user["user_id"]},
        {"$set": provider_doc},
        upsert=True,
    )
    return {"provider": provider_doc, "message": "Provider profile updated"}


@api_router.get("/copy-trading/providers")
async def list_copy_trading_providers():
    providers = await db.copy_trading_providers.find({}, {"_id": 0}).to_list(500)
    return {"providers": providers}


@api_router.post("/copy-trading/follow")
async def follow_copy_trading(payload: CopyTradingFollowCreate, user: dict = Depends(get_current_user)):
    if payload.provider_user_id == user["user_id"]:
        raise HTTPException(status_code=400, detail="You cannot follow yourself")

    provider = await db.copy_trading_providers.find_one({"provider_user_id": payload.provider_user_id}, {"_id": 0})
    if not provider:
        raise HTTPException(status_code=404, detail="Provider not found")

    key_doc = await db.exchange_api_keys.find_one({
        "user_id": user["user_id"],
        "exchange_id": payload.exchange_id,
        "is_connected": True
    }, {"_id": 0})
    if not key_doc:
        raise HTTPException(status_code=400, detail="Exchange must be connected before following")

    link_doc = {
        "link_id": f"copy_{uuid.uuid4().hex[:12]}",
        "provider_user_id": payload.provider_user_id,
        "follower_user_id": user["user_id"],
        "exchange_id": payload.exchange_id,
        "allocation_pct": payload.allocation_pct,
        "multiplier": payload.multiplier,
        "max_trade_usd": payload.max_trade_usd,
        "active": payload.active,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }

    await db.copy_trading_links.update_one(
        {"provider_user_id": payload.provider_user_id, "follower_user_id": user["user_id"]},
        {"$set": link_doc},
        upsert=True,
    )
    return {"link": link_doc, "message": "Copy trading follow updated"}


@api_router.get("/copy-trading/following")
async def get_copy_trading_following(user: dict = Depends(get_current_user)):
    links = await db.copy_trading_links.find({"follower_user_id": user["user_id"]}, {"_id": 0}).to_list(500)
    return {"following": links}


@api_router.get("/copy-trading/followers")
async def get_copy_trading_followers(user: dict = Depends(get_current_user)):
    links = await db.copy_trading_links.find({"provider_user_id": user["user_id"]}, {"_id": 0}).to_list(500)
    return {"followers": links}


@api_router.delete("/copy-trading/follow/{provider_user_id}")
async def unfollow_copy_trading(provider_user_id: str, user: dict = Depends(get_current_user)):
    result = await db.copy_trading_links.delete_one({
        "provider_user_id": provider_user_id,
        "follower_user_id": user["user_id"],
    })
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Follow relationship not found")
    return {"message": "Unfollowed successfully"}


# ==================== MARKET DATA ENDPOINTS ====================

@api_router.get("/market/trending")
async def get_trending():
    """Get trending cryptocurrencies"""
    coins = await market_service.get_trending_coins()
    return {"coins": coins}


@api_router.get("/health/runtime-dependencies")
async def get_runtime_dependencies_health():
    """
    Runtime dependency health for production-like validation (no stubs).
    """
    return _runtime_dependency_status()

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

@api_router.get("/market/cost-model/{exchange_id}")
async def get_exchange_cost_model(exchange_id: str, user: dict = Depends(get_current_user)):
    costs = get_exchange_costs(exchange_id)
    return {
        "exchange_id": exchange_id,
        "costs": {
            "maker_fee_pct": costs.maker_fee_pct,
            "taker_fee_pct": costs.taker_fee_pct,
            "funding_pct_8h": costs.funding_pct_8h,
            "withdraw_pct": costs.withdraw_pct,
            "network_pct": costs.network_pct,
            "slippage_pct": costs.slippage_pct,
            "entry_exit_fee_pct": costs.entry_exit_fee_pct,
            "total_roundtrip_cost_pct": costs.total_roundtrip_cost_pct,
        },
    }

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
        
        ohlcv = await exchange_service.get_ohlcv(exchange, symbol, timeframe, limit=300)
        ticker = await exchange_service.get_ticker(exchange, symbol)
        indicators = aegis_ai.compute_indicators(ohlcv)
        return {
            "data": ohlcv,
            "ticker": ticker,
            "indicators": indicators,
            "symbol": symbol,
            "exchange_id": exchange_id,
            "timeframe": timeframe,
        }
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
    total_bots = await db.bots.count_documents({"user_id": user["user_id"]})
    active_bots = await db.bots.count_documents({"user_id": user["user_id"], "status": "running"})
    connected_exchanges = await db.exchange_api_keys.count_documents({"user_id": user["user_id"], "is_connected": True})
    trades = await db.trades.find({"user_id": user["user_id"]}, {"_id": 0}).sort("created_at", -1).to_list(5000)
    commissions = await db.profit_shares.find({"user_id": user["user_id"]}, {"_id": 0}).to_list(5000)
    referral_rewards = await db.profit_shares.find({"referred_by_user_id": user["user_id"]}, {"_id": 0}).to_list(5000)
    analytics = _build_trade_analytics(trades, commissions)
    billing_profile = await get_billing_profile(user)

    return {
        "total_bots": total_bots,
        "active_bots": active_bots,
        "connected_exchanges": connected_exchanges,
        "total_trades": analytics["summary"]["total_operations"],
        "total_profit_usd": analytics["summary"]["total_profit_usd"],
        "win_rate": analytics["summary"]["win_rate"],
        "winning_operations": analytics["summary"]["winning_operations"],
        "losing_operations": analytics["summary"]["losing_operations"],
        "platform_commissions_usd": analytics["summary"]["platform_commissions_usd"],
        "referral_rewards_generated_usd": round(sum(float(item.get("referral_amount_usd") or 0.0) for item in referral_rewards), 2),
        "analytics": analytics,
        "billing": billing_profile["profile"],
        "recent_trades": trades[:15],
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
    trades = await db.trades.find({}, {"_id": 0}).sort("created_at", -1).to_list(10000)
    profit_shares = await db.profit_shares.find({}, {"_id": 0}).to_list(10000)
    active_bots = await db.bots.count_documents({"status": "running"})
    billing_config = await _get_billing_config()
    analytics = _build_trade_analytics(trades, profit_shares)
    total_referrals = await db.users.count_documents({"referred_by_code": {"$ne": None}})

    return {
        "total_users": total_users,
        "total_pnl": analytics["summary"]["total_profit_usd"],
        "active_bots": active_bots,
        "total_commissions_usd": analytics["summary"]["platform_commissions_usd"],
        "total_referral_rewards_usd": analytics["summary"]["referral_rewards_usd"],
        "total_referrals": total_referrals,
        "billing_config": billing_config,
        "analytics": analytics,
    }


@api_router.get("/admin/billing/config")
async def get_admin_billing_config(admin: dict = Depends(verify_admin)):
    config = await _get_billing_config()
    recent_profit_shares = await db.profit_shares.find({}, {"_id": 0}).sort("created_at", -1).limit(50).to_list(50)
    return {"config": config, "recent_profit_shares": recent_profit_shares}


@api_router.put("/admin/billing/config")
async def update_admin_billing_config(
    payload: AdminBillingConfigUpdate,
    admin: dict = Depends(verify_admin)
):
    update_data = payload.model_dump()
    update_data.update({
        "type": "billing_config",
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "updated_by": admin["user_id"],
    })
    await db.system_config.update_one({"type": "billing_config"}, {"$set": update_data}, upsert=True)
    return await get_admin_billing_config(admin)


@api_router.get("/admin/referrals")
async def get_admin_referrals(admin: dict = Depends(verify_admin), limit: int = 100):
    users = await db.users.find({}, {
        "_id": 0,
        "user_id": 1,
        "name": 1,
        "email": 1,
        "referral_code": 1,
        "referred_by_code": 1,
        "referral_earnings_usd": 1,
        "referral_conversions": 1,
        "referral_wallet_address": 1,
        "payout_wallet_address": 1,
    }).to_list(limit)
    shares = await db.profit_shares.find({}, {"_id": 0}).sort("created_at", -1).limit(limit).to_list(limit)
    return {"users": users, "profit_shares": shares}

@api_router.get("/admin/bots/catalog")
async def get_admin_bot_catalog(admin: dict = Depends(verify_admin)):
    """Catálogo completo de bots con disponibilidad y metadatos"""
    return {"bots": bot_executor.get_bot_catalog()}

@api_router.get("/admin/bots/training-config")
async def get_admin_bot_training_config(admin: dict = Depends(verify_admin)):
    """Obtener configuración global de entrenamiento automático de bots"""
    config_doc = await db.system_config.find_one(
        {"type": "bot_training_config"},
        {"_id": 0}
    )

    if not config_doc:
        config_doc = {
            "type": "bot_training_config",
            "auto_training_enabled": True,
            "training_interval_hours": 2,
            "historical_lookback_days": 180,
            "supported_libraries": [
                "Stable-Baselines3",
                "FinRL",
                "vectorbt",
                "Freqtrade"
            ],
            "last_training_at": None,
            "last_training_status": "not_started",
            "updated_at": datetime.now(timezone.utc).isoformat()
        }

    return config_doc

@api_router.put("/admin/bots/training-config")
async def update_admin_bot_training_config(
    payload: Dict[str, Any],
    admin: dict = Depends(verify_admin)
):
    """Actualizar configuración global de entrenamiento automático"""
    config = {
        "type": "bot_training_config",
        "auto_training_enabled": bool(payload.get("auto_training_enabled", True)),
        "training_interval_hours": max(1, int(payload.get("training_interval_hours", 2))),
        "historical_lookback_days": max(30, int(payload.get("historical_lookback_days", 180))),
        "supported_libraries": payload.get("supported_libraries", [
            "Stable-Baselines3",
            "FinRL",
            "vectorbt",
            "Freqtrade"
        ]),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }

    current = await db.system_config.find_one({"type": "bot_training_config"}, {"_id": 0})
    if current:
        config["last_training_at"] = current.get("last_training_at")
        config["last_training_status"] = current.get("last_training_status", "not_started")
    else:
        config["last_training_at"] = None
        config["last_training_status"] = "not_started"

    await db.system_config.update_one(
        {"type": "bot_training_config"},
        {"$set": config},
        upsert=True
    )

    return {
        "message": "Bot training configuration updated",
        "config": config
    }

@api_router.post("/admin/bots/retrain")
async def trigger_admin_bot_retraining(admin: dict = Depends(verify_admin)):
    """Registrar una solicitud de reentrenamiento global para los 20 bots"""
    timestamp = datetime.now(timezone.utc).isoformat()
    await db.system_config.update_one(
        {"type": "bot_training_config"},
        {"$set": {
            "type": "bot_training_config",
            "auto_training_enabled": True,
            "training_requested_at": timestamp,
            "last_training_at": timestamp,
            "last_training_status": "queued",
            "updated_at": timestamp,
            "supported_libraries": [
                "Stable-Baselines3",
                "FinRL",
                "vectorbt",
                "Freqtrade"
            ],
        }},
        upsert=True
    )

    await db.bot_training_jobs.insert_one({
        "job_id": f"train_{uuid.uuid4().hex[:12]}",
        "triggered_by": admin["user_id"],
        "scope": "all_bots",
        "status": "queued",
        "requested_at": timestamp,
        "libraries": [
            "Stable-Baselines3",
            "FinRL",
            "vectorbt",
            "Freqtrade"
        ],
    })

    return {
        "message": "Bot retraining queued",
        "status": "queued",
        "requested_at": timestamp
    }

@api_router.get("/admin/aegisia/pipeline/status")
async def get_aegisia_pipeline_status(admin: dict = Depends(verify_admin)):
    """Estado de jobs de ingesta, validación, entrenamiento y monitoring."""
    return await aegis_pipeline.get_pipeline_status()

@api_router.post("/admin/aegisia/pipeline/ingest")
async def run_aegisia_ingestion(admin: dict = Depends(verify_admin)):
    """Ejecutar ingesta versionada del conocimiento local."""
    return await aegis_pipeline.ingest_local_knowledge()

@api_router.post("/admin/aegisia/pipeline/validate")
async def run_aegisia_validation(admin: dict = Depends(verify_admin)):
    """Validar datasets locales de conocimiento."""
    return await aegis_pipeline.validate_local_knowledge()

@api_router.post("/admin/aegisia/pipeline/sync-repositories")
async def run_aegisia_repository_sync(admin: dict = Depends(verify_admin)):
    """Sincronizar repositorios externos referenciados por AegisIA."""
    return await aegis_pipeline.sync_external_repositories()

@api_router.post("/admin/aegisia/pipeline/backtest-running-bots")
async def run_aegisia_backtests(admin: dict = Depends(verify_admin)):
    """Lanzar backtests básicos para bots existentes."""
    bots = await db.bots.find({}, {"_id": 0}).to_list(100)
    results = []
    for bot in bots:
        results.append(await aegis_pipeline.run_backtest_for_bot(bot))
    return {"status": "completed", "results": results}

@api_router.post("/admin/aegisia/pipeline/refresh-learning")
async def refresh_aegisia_learning(admin: dict = Depends(verify_admin)):
    """Recalcular el estado de aprendizaje continuo."""
    return await aegis_pipeline.refresh_learning_state()

@api_router.post("/admin/aegisia/pipeline/quant-train-running-bots")
async def run_quant_training_running_bots(admin: dict = Depends(verify_admin)):
    """Entrenamiento cuantitativo con walk-forward y validación out-of-sample."""
    bots = await db.bots.find({"status": "running"}, {"_id": 0}).to_list(200)
    results = []
    for bot in bots:
        results.append(await aegis_pipeline.run_quant_training_for_bot(bot))
    return {"status": "completed", "trained": len(results), "results": results}

@api_router.post("/admin/aegisia/pipeline/retraining-policy")
async def run_retraining_policy(admin: dict = Depends(verify_admin)):
    """Evalúa drift y desempeño OOS para encolar retraining formal."""
    return await aegis_pipeline.apply_retraining_policy()

@api_router.get("/admin/aegisia/pipeline/quant-summary")
async def get_quant_training_summary(admin: dict = Depends(verify_admin)):
    latest = await db.aegisia_quant_training.find({}, {"_id": 0}).sort("evaluated_at", -1).limit(50).to_list(50)
    triggered = [d for d in latest if (d.get("drift") or {}).get("trigger_retrain")]
    non_positive = [d for d in latest if float(d.get("out_sample_reward") or 0) <= 0]
    return {
        "latest_runs": latest,
        "drift_trigger_count": len(triggered),
        "non_positive_oos_count": len(non_positive),
    }


@api_router.get("/admin/aegisia/institutional-report")
async def get_admin_institutional_report(
    exchange_id: Optional[str] = None,
    symbol: str = "BTC/USDT",
    timeframe: str = "1h",
    admin: dict = Depends(verify_admin),
):
    """
    Panel administrativo para revisar señal institucional y sus confluencias.
    """
    bundle = await aegis_ai.institutional_analysis_bundle(
        admin["user_id"],
        {"exchange_id": exchange_id, "symbol": symbol, "timeframe": timeframe}
    )
    return {
        "report": bundle,
        "generated_at": datetime.now(timezone.utc).isoformat(),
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
        user["referral_code"] = user.get("referral_code")
        user["referred_by_code"] = user.get("referred_by_code")
        user["referral_wallet_address"] = user.get("referral_wallet_address")
        user["payout_wallet_address"] = user.get("payout_wallet_address")
    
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

# ==================== AEGISIA / LEGACY CHATBOT ENDPOINTS ====================

async def _chat_with_aegisia_impl(message: str, context: Optional[Dict], user: dict):
    context = context or {}
    response = await aegis_ai.process_message(user["user_id"], message, context)
    return {
        "assistant": "AegisIA",
        "response": response,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

@api_router.post("/aegisia/chat")
async def chat_with_aegisia(message: str, context: Optional[Dict] = None, user: dict = Depends(get_current_user)):
    """Chat principal con AegisIA."""
    return await _chat_with_aegisia_impl(message, context, user)

@api_router.get("/aegisia/history")
async def get_aegisia_history(user: dict = Depends(get_current_user)):
    """Historial de conversación con AegisIA."""
    history = await aegis_ai.get_conversation_history(user["user_id"])
    return {"assistant": "AegisIA", "history": history}

@api_router.get("/aegisia/knowledge-base")
async def get_aegisia_knowledge(admin: dict = Depends(verify_admin)):
    """Resumen del conocimiento cargado por AegisIA."""
    return await aegis_ai.get_knowledge_overview()

@api_router.get("/aegisia/repository-cache")
async def get_aegisia_repository_cache(admin: dict = Depends(verify_admin), limit: int = 20):
    """Obtener repositorios externos sincronizados y cacheados para AegisIA."""
    repos = await db.aegisia_external_repo_cache.find({}, {"_id": 0}).sort("synced_at", -1).limit(limit).to_list(limit)
    return {"repositories": repos}

@api_router.post("/aegisia/add-knowledge")
async def add_aegisia_knowledge(category: str, data: str, admin: dict = Depends(verify_admin)):
    """Agregar conocimiento a AegisIA."""
    await aegis_ai.add_knowledge(category, data)
    return {"message": "Knowledge added successfully", "assistant": "AegisIA"}

@api_router.get("/aegisia/market-analysis")
async def get_aegisia_market_analysis(
    exchange_id: Optional[str] = None,
    symbol: str = "BTC/USDT",
    timeframe: str = "1h",
    user: dict = Depends(get_current_user)
):
    """Análisis analítico de mercado con datos del exchange y noticias."""
    response = await aegis_ai.analyze_market_state(
        user["user_id"],
        {"exchange_id": exchange_id, "symbol": symbol, "timeframe": timeframe}
    )
    return {
        "assistant": "AegisIA",
        "response": response,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

@api_router.get("/aegisia/predict")
async def get_aegisia_prediction(
    exchange_id: Optional[str] = None,
    symbol: str = "BTC/USDT",
    timeframe: str = "1h",
    user: dict = Depends(get_current_user)
):
    """Predicción buy/sell/hold y estrategia sugerida usando cálculos Python."""
    snapshot = await aegis_ai.build_market_snapshot(
        user["user_id"],
        {"exchange_id": exchange_id, "symbol": symbol, "timeframe": timeframe}
    )
    news = await market_service.get_crypto_news(limit=8)
    prediction = await aegis_ai.predictor.predict(snapshot, news, aegis_ai.knowledge_base.get("market_regimes", []))
    return {
        "assistant": "AegisIA",
        "snapshot": snapshot,
        "prediction": prediction,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


@api_router.get("/aegisia/institutional-signal")
async def get_aegisia_institutional_signal(
    exchange_id: Optional[str] = None,
    symbol: str = "BTC/USDT",
    timeframe: str = "1h",
    user: dict = Depends(get_current_user)
):
    """Señal institucional con confluencias (macro + SMC + estructura + sesión + liquidez)."""
    bundle = await aegis_ai.institutional_analysis_bundle(
        user["user_id"],
        {"exchange_id": exchange_id, "symbol": symbol, "timeframe": timeframe}
    )
    return {
        "assistant": "AegisIA",
        "bundle": bundle,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


@api_router.get("/aegisia/world-monitor-status")
async def get_aegisia_world_monitor_status(user: dict = Depends(get_current_user)):
    """Estado de integración del repositorio WorldMonitor dentro de AegisIA."""
    await aegis_ai.load_knowledge()
    context = await aegis_ai._world_monitor_context()
    return {
        "assistant": "AegisIA",
        "world_monitor": context,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

@api_router.get("/aegisia/market-history")
async def get_aegisia_market_history(user: dict = Depends(get_current_user), limit: int = 50):
    """Historial de snapshots capturados por el worker para bots del usuario."""
    bot_ids = [
        bot["bot_id"]
        for bot in await db.bots.find({"user_id": user["user_id"]}, {"_id": 0, "bot_id": 1}).to_list(100)
    ]
    history = await db.aegisia_market_history.find(
        {"bot_id": {"$in": bot_ids}},
        {"_id": 0}
    ).sort("captured_at", -1).limit(limit).to_list(limit)
    return {"history": history}

@api_router.post("/aegisia/execute-trade")
async def aegisia_execute_trade(
    exchange_id: str,
    symbol: str,
    side: str,
    amount: float,
    market_type: str = "spot",
    leverage: int = 1,
    user: dict = Depends(get_current_user)
):
    """AegisIA ejecuta un trade por el usuario."""
    try:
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
            amount,
            market_type=market_type,
            leverage=leverage
        )
        
        trade_id = f"trade_{uuid.uuid4().hex[:12]}"
        trade_doc = {
            "trade_id": trade_id,
            "user_id": user["user_id"],
            "bot_id": None,
            "exchange_id": exchange_id,
            "symbol": symbol,
            "order_type": "market",
            "side": side,
            "market_type": market_type,
            "amount": amount,
            "price": order.get('price', 0),
            "leverage": leverage,
            "status": order.get('status', 'open'),
            "order_id": order.get('id'),
            "executed_by": "aegisia",
            "profit_loss_usd": None,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        await db.trades.insert_one(trade_doc)
        copy_result = await _execute_copy_trading_for_trade(trade_doc)
        
        return {
            "message": f"Trade executed by AegisIA: {side} {amount} {symbol}",
            "trade_id": trade_id,
            "order": order,
            "copy_trading": copy_result
        }
        
    except Exception as e:
        logger.error(f"AegisIA trade error: {e}")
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
    await aegis_worker.stop()
    client.close()
