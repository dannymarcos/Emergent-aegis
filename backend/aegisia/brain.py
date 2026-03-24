import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

from motor.motor_asyncio import AsyncIOMotorDatabase

from exchange_service import ExchangeService
from market_service import MarketDataService
from arbitrage_service import ArbitrageService
from encryption import decrypt_data
from aegis_ai.predictor import AegisPredictor

logger = logging.getLogger(__name__)


class AegisIABrain:
    """
    AegisIA - Asistente analítico de trading con memoria persistente y conocimiento bootstrap.
    Motor principal de AegisIA para análisis institucional y ejecución asistida.
    """

    def __init__(
        self,
        db: AsyncIOMotorDatabase,
        exchange_service: Optional[ExchangeService] = None,
        market_service: Optional[MarketDataService] = None,
        arbitrage_service: Optional[ArbitrageService] = None,
    ):
        self.db = db
        self.exchange_service = exchange_service or ExchangeService()
        self.market_service = market_service or MarketDataService()
        self.arbitrage_service = arbitrage_service or ArbitrageService()
        self.predictor = AegisPredictor(db)
        self.data_dir = Path(__file__).resolve().parent.parent / "aegis_ai" / "data"
        self.knowledge_base = {
            "crypto_basics": [],
            "trading_strategies": [],
            "market_analysis": [],
            "risk_management": [],
            "news_analysis": [],
            "technical_indicators": [],
            "fiat_strategies": [],
            "execution_playbooks": [],
            "source_repositories": [],
            "market_regimes": [],
        }

    async def load_knowledge(self):
        """Cargar base de conocimiento desde MongoDB e inyectar bootstrap local si falta."""
        try:
            knowledge_doc = await self.db.aegisia_knowledge.find_one({"type": "knowledge_base"})
            if knowledge_doc:
                self.knowledge_base.update(knowledge_doc.get("data", {}))

            await self.bootstrap_knowledge()
        except Exception as e:
            logger.error(f"Error loading knowledge: {e}")

    async def bootstrap_knowledge(self):
        """Inicializa conocimiento base de indicadores y estrategias desde archivos JSON locales."""
        bootstrap_payload = {
            "technical_indicators": self._load_dataset("indicators.json", "indicators"),
            "trading_strategies": self._load_dataset("strategies.json", "strategies"),
            "source_repositories": self._load_dataset("source_repositories.json", "repositories"),
            "market_regimes": self._load_dataset("market_regimes.json", "playbooks"),
        }

        if bootstrap_payload["trading_strategies"]:
            bootstrap_payload["fiat_strategies"] = [
                strategy
                for strategy in bootstrap_payload["trading_strategies"]
                if "fiat" in strategy.get("market", "") or "forex" in strategy.get("market", "")
            ]
            bootstrap_payload["execution_playbooks"] = [
                {
                    "name": strategy.get("name"),
                    "used_for": strategy.get("core_logic"),
                    "market": strategy.get("market"),
                }
                for strategy in bootstrap_payload["trading_strategies"]
            ]

        changed = False
        for category, entries in bootstrap_payload.items():
            if entries and not self.knowledge_base.get(category):
                self.knowledge_base[category] = entries
                changed = True

        if changed:
            await self.save_knowledge()

    def _load_dataset(self, filename: str, key: str) -> List[Dict]:
        path = self.data_dir / filename
        if not path.exists():
            return []
        try:
            return json.loads(path.read_text()).get(key, [])
        except Exception as e:
            logger.error(f"Error reading dataset {filename}: {e}")
            return []

    async def save_knowledge(self):
        """Guardar base de conocimiento en MongoDB."""
        try:
            await self.db.aegisia_knowledge.update_one(
                {"type": "knowledge_base"},
                {"$set": {
                    "data": self.knowledge_base,
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }},
                upsert=True
            )
        except Exception as e:
            logger.error(f"Error saving knowledge: {e}")

    async def add_knowledge(self, category: str, data: str):
        """Agregar conocimiento a la base de datos."""
        if category not in self.knowledge_base:
            self.knowledge_base[category] = []

        self.knowledge_base[category].append({
            "content": data,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
        await self.save_knowledge()

    async def process_message(self, user_id: str, message: str, context: Optional[Dict] = None) -> str:
        """Procesar mensaje del usuario con memoria, conocimiento y análisis heurístico."""
        context = context or {}
        message_lower = message.lower()

        await self.load_knowledge()
        await self.save_conversation(user_id, message, "user", context)
        memory = await self.get_memory_context(user_id)

        if any(word in message_lower for word in ["indicador", "indicadores", "rsi", "macd", "ema", "bollinger"]):
            response = self.explain_indicators(message_lower)
        elif any(word in message_lower for word in ["repositorio", "repositorios", "source", "fuente", "github"]):
            response = self.explain_source_repositories(message_lower)
        elif any(word in message_lower for word in ["volatilidad", "volumen", "sesión", "sesion", "lateral", "tendencia", "institucional"]):
            response = self.explain_market_regimes(message_lower)
        elif any(word in message_lower for word in ["estrategia", "estrategias", "forex", "fiat", "crypto", "criptos"]):
            response = self.explain_strategies(message_lower)
        elif any(word in message_lower for word in ["mercado", "market", "análisis", "analisis"]):
            response = await self.analyze_market_state(user_id, context)
        elif any(word in message_lower for word in ['comprar', 'buy', 'entrar']):
            response = await self.analyze_buy_opportunity(user_id, context)
        elif any(word in message_lower for word in ['vender', 'sell', 'salir']):
            response = await self.analyze_sell_opportunity(user_id, context)
        elif any(word in message_lower for word in ['hold', 'esperar', 'mantener', 'hodl']):
            response = await self.analyze_hold_decision(user_id, context)
        elif any(word in message_lower for word in ['precio', 'price', 'cotización', 'cotizacion']):
            response = await self.get_price_info(user_id, context)
        elif any(word in message_lower for word in ['noticias', 'news']):
            response = await self.get_news_summary(context)
        elif any(word in message_lower for word in ['balance', 'saldo']):
            response = await self.get_balance_info(user_id)
        elif any(word in message_lower for word in ['bot', 'automatiza', 'automatico', 'automático']):
            response = await self.recommend_bot_strategy(context)
        elif any(word in message_lower for word in ['arbitraje', 'arbitrage']):
            response = await self.find_arbitrage_opportunities(user_id)
        else:
            response = self.general_response(memory)

        await self.save_conversation(user_id, response, "assistant", {"memory_excerpt": memory})
        return response

    async def save_conversation(self, user_id: str, message: str, sender: str, metadata: Optional[Dict] = None):
        try:
            await self.db.aegisia_conversations.insert_one({
                "user_id": user_id,
                "message": message,
                "sender": sender,
                "metadata": metadata or {},
                "timestamp": datetime.now(timezone.utc).isoformat()
            })
        except Exception as e:
            logger.error(f"Error saving conversation: {e}")

    async def get_conversation_history(self, user_id: str, limit: int = 50) -> List[Dict]:
        try:
            conversations = await self.db.aegisia_conversations.find(
                {"user_id": user_id},
                {"_id": 0}
            ).sort("timestamp", -1).limit(limit).to_list(limit)
            return list(reversed(conversations))
        except Exception as e:
            logger.error(f"Error getting conversation history: {e}")
            return []

    async def get_memory_context(self, user_id: str, limit: int = 20) -> str:
        history = await self.get_conversation_history(user_id, limit=limit)
        if not history:
            return "Sin memoria previa registrada."
        fragments = [f"{entry.get('sender')}: {entry.get('message')}" for entry in history[-8:]]
        return "\n".join(fragments)

    async def _get_user_exchange(self, user_id: str, requested_exchange: Optional[str] = None):
        query = {"user_id": user_id, "is_connected": True}
        if requested_exchange:
            query["exchange_id"] = requested_exchange
        key_doc = await self.db.exchange_api_keys.find_one(query, {"_id": 0})
        if not key_doc:
            return None, None
        exchange = await self.exchange_service.initialize_exchange(
            key_doc["exchange_id"],
            key_doc["api_key"],
            decrypt_data(key_doc["api_secret_encrypted"]),
            decrypt_data(key_doc["api_passphrase_encrypted"]) if key_doc.get("api_passphrase_encrypted") else None,
            key_doc.get("testnet", False)
        )
        return exchange, key_doc

    async def build_market_snapshot(self, user_id: str, context: Dict) -> Dict:
        exchange_id = context.get("exchange_id")
        symbol = context.get("symbol", "BTC/USDT")
        timeframe = context.get("timeframe", "1h")
        exchange, key_doc = await self._get_user_exchange(user_id, exchange_id)

        if not exchange or not key_doc:
            return {
                "symbol": symbol,
                "exchange_id": exchange_id or "not_connected",
                "status": "no_exchange"
            }

        ticker = await self.exchange_service.get_ticker(exchange, symbol)
        ohlcv = await self.exchange_service.get_ohlcv(exchange, symbol, timeframe=timeframe, limit=120)
        indicators = self.compute_indicators(ohlcv)
        return {
            "symbol": symbol,
            "exchange_id": key_doc["exchange_id"],
            "timeframe": timeframe,
            "ticker": ticker,
            "ohlcv_points": len(ohlcv),
            "indicators": indicators,
        }

    def compute_indicators(self, ohlcv: List[List[float]]) -> Dict:
        if not ohlcv:
            return {}

        closes = [float(candle[4]) for candle in ohlcv if len(candle) >= 5]
        highs = [float(candle[2]) for candle in ohlcv if len(candle) >= 3]
        lows = [float(candle[3]) for candle in ohlcv if len(candle) >= 4]
        volumes = [float(candle[5]) for candle in ohlcv if len(candle) >= 6]
        if len(closes) < 30:
            return {"last_close": closes[-1] if closes else None}

        def sma(values, period):
            return sum(values[-period:]) / period

        def ema(values, period):
            multiplier = 2 / (period + 1)
            current = sum(values[:period]) / period
            for price in values[period:]:
                current = ((price - current) * multiplier) + current
            return current

        def rsi(values, period=14):
            gains, losses = [], []
            for i in range(1, len(values)):
                diff = values[i] - values[i - 1]
                gains.append(max(diff, 0))
                losses.append(abs(min(diff, 0)))
            avg_gain = sum(gains[-period:]) / period if gains[-period:] else 0
            avg_loss = sum(losses[-period:]) / period if losses[-period:] else 0.000001
            rs = avg_gain / avg_loss if avg_loss else 0
            return 100 - (100 / (1 + rs))

        ema_fast = ema(closes, 12)
        ema_slow = ema(closes, 26)
        macd = ema_fast - ema_slow
        signal = macd * 0.8
        std20 = (sum((price - sma(closes, 20)) ** 2 for price in closes[-20:]) / 20) ** 0.5
        atr = sum((highs[i] - lows[i]) for i in range(-14, 0)) / 14
        avg_volume = sum(volumes[-20:]) / 20 if volumes[-20:] else 0

        return {
            "last_close": closes[-1],
            "ema_20": round(ema(closes, 20), 4),
            "ema_50": round(ema(closes, 50), 4),
            "sma_20": round(sma(closes, 20), 4),
            "rsi_14": round(rsi(closes, 14), 2),
            "macd": round(macd, 4),
            "macd_signal": round(signal, 4),
            "bollinger_upper": round(sma(closes, 20) + 2 * std20, 4),
            "bollinger_lower": round(sma(closes, 20) - 2 * std20, 4),
            "atr_14": round(atr, 4),
            "avg_volume_20": round(avg_volume, 2),
        }

    def recommend_position_plan(self, market_snapshot: Dict) -> Dict:
        indicators = market_snapshot.get("indicators", {})
        rsi = indicators.get("rsi_14", 50)
        last_close = indicators.get("last_close", 0)
        ema20 = indicators.get("ema_20", last_close)
        ema50 = indicators.get("ema_50", last_close)

        if not last_close:
            return {
                "bias": "neutral",
                "strategy": "Esperar más datos",
                "capital_pct": 0,
                "leverage": 1,
                "confidence": "low",
            }

        bullish = last_close >= ema20 >= ema50
        bearish = last_close <= ema20 <= ema50

        if bullish and rsi < 68:
            return {
                "bias": "bullish",
                "strategy": "Trend Following / Momentum",
                "capital_pct": 35,
                "leverage": 2,
                "confidence": "medium-high",
            }
        if bearish and rsi > 35:
            return {
                "bias": "bearish",
                "strategy": "Short trend / hedge",
                "capital_pct": 20,
                "leverage": 2,
                "confidence": "medium",
            }
        return {
            "bias": "range",
            "strategy": "Mean Reversion o Grid controlado",
            "capital_pct": 15,
            "leverage": 1,
            "confidence": "medium",
        }

    def _utc_session(self, dt: datetime) -> str:
        hour = dt.hour
        if 0 <= hour < 8:
            return "asia"
        if 8 <= hour < 13:
            return "london"
        if 13 <= hour < 22:
            return "new_york"
        return "off_hours"

    def _session_profile(self, dt: datetime) -> Dict:
        session = self._utc_session(dt)
        overlap = 13 <= dt.hour < 16
        return {
            "session": session,
            "is_overlap_london_ny": overlap,
            "quality": "high" if overlap or session in {"london", "new_york"} else "low",
        }

    def _macro_bias_from_news(self, news: List[Dict]) -> Dict:
        risk_on_keywords = ["approval", "growth", "inflow", "adoption", "record", "easing"]
        risk_off_keywords = ["war", "crisis", "ban", "sanction", "hack", "lawsuit", "liquidation", "outflow"]
        score = 0
        hits = []
        for item in news[:12]:
            title = (item.get("title") or "").lower()
            for kw in risk_on_keywords:
                if kw in title:
                    score += 1
                    hits.append(f"+{kw}")
            for kw in risk_off_keywords:
                if kw in title:
                    score -= 1
                    hits.append(f"-{kw}")

        if score >= 2:
            regime = "risk_on"
        elif score <= -2:
            regime = "risk_off"
        else:
            regime = "neutral"

        return {
            "score": score,
            "regime": regime,
            "evidence": hits[:10],
        }

    async def _world_monitor_context(self) -> Dict:
        """
        Integrates WorldMonitor repository context (if configured and synced).
        """
        repos = self.knowledge_base.get("source_repositories", [])
        wm_repo = next((r for r in repos if "worldmonitor" in (r.get("url", "").lower() + r.get("name", "").lower())), None)
        if not wm_repo:
            return {"enabled": False, "repo_detected": False, "cached": False}

        cache_doc = None
        try:
            if self.db is not None:
                cache_doc = await self.db.aegisia_external_repo_cache.find_one({"url": wm_repo.get("url")}, {"_id": 0})
        except Exception as exc:
            logger.error(f"Error reading WorldMonitor cache: {exc}")

        return {
            "enabled": True,
            "repo_detected": True,
            "repo_name": wm_repo.get("name"),
            "repo_url": wm_repo.get("url"),
            "cached": bool(cache_doc),
            "readme_excerpt": (cache_doc or {}).get("readme_excerpt", "")[:1000] if cache_doc else "",
            "focus": wm_repo.get("focus", []),
        }

    def _detect_liquidity_events(self, ohlcv: List[List[float]]) -> Dict:
        if len(ohlcv) < 30:
            return {"equal_highs": False, "equal_lows": False, "liquidity_sweep": False, "fvg_present": False}

        highs = [float(c[2]) for c in ohlcv if len(c) >= 3]
        lows = [float(c[3]) for c in ohlcv if len(c) >= 4]
        closes = [float(c[4]) for c in ohlcv if len(c) >= 5]

        recent_high = max(highs[-8:])
        prev_high = max(highs[-20:-8]) if len(highs) >= 20 else max(highs[:-8])
        recent_low = min(lows[-8:])
        prev_low = min(lows[-20:-8]) if len(lows) >= 20 else min(lows[:-8])

        equal_highs = abs(recent_high - prev_high) / max(abs(recent_high), 1) < 0.0015
        equal_lows = abs(recent_low - prev_low) / max(abs(recent_low), 1) < 0.0015

        last_wick_up = highs[-1] - max(closes[-1], closes[-2])
        liquidity_sweep = (equal_highs and last_wick_up > (highs[-1] - lows[-1]) * 0.4) or (
            equal_lows and (min(closes[-1], closes[-2]) - lows[-1]) > (highs[-1] - lows[-1]) * 0.4
        )

        fvg_present = False
        if len(ohlcv) >= 3:
            c1 = ohlcv[-3]
            c3 = ohlcv[-1]
            fvg_present = float(c3[3]) > float(c1[2]) or float(c3[2]) < float(c1[3])

        return {
            "equal_highs": equal_highs,
            "equal_lows": equal_lows,
            "liquidity_sweep": liquidity_sweep,
            "fvg_present": fvg_present,
        }

    def _market_structure(self, indicators: Dict) -> Dict:
        last_close = float(indicators.get("last_close") or 0)
        ema20 = float(indicators.get("ema_20") or last_close or 0)
        ema50 = float(indicators.get("ema_50") or last_close or 0)
        if last_close > ema20 > ema50:
            return {"state": "trending_up", "bos": True, "choch": False}
        if last_close < ema20 < ema50:
            return {"state": "trending_down", "bos": True, "choch": False}
        if abs(ema20 - ema50) / max(abs(last_close), 1) < 0.004:
            return {"state": "accumulation_or_distribution", "bos": False, "choch": True}
        return {"state": "transition", "bos": False, "choch": True}

    def _institutional_signal(self, snapshot: Dict, prediction: Dict, macro: Dict, liquidity: Dict, session: Dict) -> Dict:
        confluences = []
        structure = self._market_structure(snapshot.get("indicators", {}))

        if macro["regime"] in {"risk_on", "risk_off"}:
            confluences.append("macro_bias")
        if structure.get("bos") or structure.get("choch"):
            confluences.append("market_structure")
        if liquidity.get("liquidity_sweep") or liquidity.get("fvg_present"):
            confluences.append("liquidity_event")
        if session.get("quality") == "high":
            confluences.append("session_timing")
        if prediction.get("confidence", 0) >= 0.62:
            confluences.append("predictor_confidence")

        action = prediction.get("action", "hold")
        if len(confluences) < 3:
            action = "hold"

        return {
            "action": action,
            "confluences": confluences,
            "confluence_count": len(confluences),
            "structure": structure,
            "macro_regime": macro["regime"],
            "session": session,
        }

    async def institutional_analysis_bundle(self, user_id: str, context: Dict) -> Dict:
        snapshot = await self.build_market_snapshot(user_id, context)
        if snapshot.get("status") == "no_exchange":
            return {"status": "no_exchange", "snapshot": snapshot}

        news = await self.market_service.get_crypto_news(limit=8)
        prediction = await self.predictor.predict(snapshot, news, self.knowledge_base.get("market_regimes", []))
        macro = self._macro_bias_from_news(news)
        world_monitor = await self._world_monitor_context()
        if world_monitor.get("enabled"):
            macro["source"] = "WorldMonitor+News"
            if world_monitor.get("cached") and world_monitor.get("readme_excerpt"):
                # Slight confidence boost if curated macro source is available.
                macro["score"] = int(macro.get("score", 0)) + 1 if macro.get("regime") != "neutral" else int(macro.get("score", 0))
                if macro["score"] >= 2:
                    macro["regime"] = "risk_on"
                elif macro["score"] <= -2:
                    macro["regime"] = "risk_off"
        else:
            macro["source"] = "NewsOnly"
        exchange, _ = await self._get_user_exchange(user_id, snapshot.get("exchange_id"))
        liquidity_ohlcv = await self.exchange_service.get_ohlcv(
            exchange,
            snapshot.get("symbol", "BTC/USDT"),
            timeframe=snapshot.get("timeframe", "1h"),
            limit=140,
        ) if exchange else []
        liquidity = self._detect_liquidity_events(liquidity_ohlcv)
        session = self._session_profile(datetime.now(timezone.utc))
        institutional = self._institutional_signal(snapshot, prediction, macro, liquidity, session)
        return {
            "status": "ok",
            "snapshot": snapshot,
            "prediction": prediction,
            "macro": macro,
            "world_monitor": world_monitor,
            "liquidity": liquidity,
            "session": session,
            "institutional": institutional,
            "headlines": [item.get("title", "") for item in news[:5]],
        }

    async def analyze_market_state(self, user_id: str, context: Dict) -> str:
        bundle = await self.institutional_analysis_bundle(user_id, context)
        snapshot = bundle.get("snapshot", {})
        if bundle.get("status") == "no_exchange":
            return (
                "Necesito al menos un exchange conectado para analizar mercado con datos reales. "
                "Conecta una API en Settings y dime exchange_id + symbol."
            )

        news = [{"title": title} for title in bundle.get("headlines", [])]
        plan = self.recommend_position_plan(snapshot)
        prediction = bundle.get("prediction", {})
        macro = bundle.get("macro", {})
        liquidity = bundle.get("liquidity", {})
        session = bundle.get("session", {})
        institutional = bundle.get("institutional", {})
        world_monitor = bundle.get("world_monitor", {})
        indicators = snapshot.get("indicators", {})
        headlines = [item.get("title", "") for item in news[:3]]

        return (
            f"🧠 AegisIA - Análisis de mercado\n\n"
            f"Exchange: {snapshot.get('exchange_id')}\n"
            f"Símbolo: {snapshot.get('symbol')}\n"
            f"Timeframe: {snapshot.get('timeframe')}\n"
            f"Precio actual: {indicators.get('last_close')}\n"
            f"RSI(14): {indicators.get('rsi_14')}\n"
            f"EMA20 / EMA50: {indicators.get('ema_20')} / {indicators.get('ema_50')}\n"
            f"MACD / Señal: {indicators.get('macd')} / {indicators.get('macd_signal')}\n"
            f"ATR(14): {indicators.get('atr_14')}\n\n"
            f"Sesgo propuesto: {plan['bias']}\n"
            f"Predicción Python: {prediction['action'].upper()} (confianza {prediction['confidence']})\n"
            f"Régimen detectado: {prediction['regime']}\n"
            f"Estrategia sugerida: {prediction['strategy']}\n"
            f"Macro bias (WorldMonitor-style): {macro['regime']} (score {macro['score']})\n"
            f"WorldMonitor integrado: {world_monitor.get('enabled')} | cache={world_monitor.get('cached')}\n"
            f"Liquidity event: sweep={liquidity.get('liquidity_sweep')} | fvg={liquidity.get('fvg_present')}\n"
            f"Session model: {session['session']} | overlap={session['is_overlap_london_ny']}\n"
            f"Institutional signal: {institutional['action'].upper()} con {institutional['confluence_count']} confluencias\n"
            f"Capital sugerido: {plan['capital_pct']}% del efectivo disponible\n"
            f"Apalancamiento sugerido: {plan['leverage']}x\n"
            f"Confianza: {plan['confidence']}\n"
            f"Score direccional: {prediction['directional_score']}\n\n"
            f"Noticias recientes relevantes:\n- " + "\n- ".join(headlines if headlines else ["Sin noticias recientes disponibles"])
        )

    async def analyze_buy_opportunity(self, user_id: str, context: Dict) -> str:
        snapshot = await self.build_market_snapshot(user_id, context)
        indicators = snapshot.get("indicators", {})
        plan = self.recommend_position_plan(snapshot)
        return (
            f"📊 AegisIA - Plan de entrada long para {snapshot.get('symbol', context.get('symbol', 'BTC/USDT'))}\n\n"
            f"RSI actual: {indicators.get('rsi_14', 'n/d')}\n"
            f"MACD: {indicators.get('macd', 'n/d')}\n"
            f"EMA20 vs EMA50: {indicators.get('ema_20', 'n/d')} / {indicators.get('ema_50', 'n/d')}\n\n"
            f"Propuesta:\n"
            f"- Estrategia: {plan['strategy']}\n"
            f"- Capital inicial sugerido: {plan['capital_pct']}% del efectivo\n"
            f"- Apalancamiento sugerido: {plan['leverage']}x si el mercado es futures\n"
            f"- Stop loss orientativo: 1.5% - 3%\n"
            f"- Take profit escalonado: 2.5% / 5% / trailing\n"
        )

    async def analyze_sell_opportunity(self, user_id: str, context: Dict) -> str:
        snapshot = await self.build_market_snapshot(user_id, context)
        indicators = snapshot.get("indicators", {})
        return (
            f"📉 AegisIA - Plan de salida para {snapshot.get('symbol', context.get('symbol', 'BTC/USDT'))}\n\n"
            f"RSI: {indicators.get('rsi_14', 'n/d')} | MACD: {indicators.get('macd', 'n/d')}\n"
            f"Bollinger superior / inferior: {indicators.get('bollinger_upper', 'n/d')} / {indicators.get('bollinger_lower', 'n/d')}\n\n"
            f"Recomendación:\n"
            f"- Tomar ganancias parciales en zonas de extensión\n"
            f"- Mantener trailing stop si la tendencia sigue viva\n"
            f"- Reducir exposición si RSI > 70 o aparece divergencia bajista\n"
        )

    async def analyze_hold_decision(self, user_id: str, context: Dict) -> str:
        snapshot = await self.build_market_snapshot(user_id, context)
        news = await self.market_service.get_crypto_news(limit=5)
        prediction = await self.predictor.predict(snapshot, news, self.knowledge_base.get("market_regimes", []))
        indicators = snapshot.get("indicators", {})
        return (
            f"🛡️ AegisIA - Decisión de HOLD para {snapshot.get('symbol', context.get('symbol', 'BTC/USDT'))}\n\n"
            f"Acción sugerida por el motor Python: {prediction['action'].upper()} (confianza {prediction['confidence']})\n"
            f"Régimen: {prediction['regime']} | Estrategia: {prediction['strategy']}\n"
            f"RSI: {indicators.get('rsi_14', 'n/d')} | MACD: {indicators.get('macd', 'n/d')}\n"
            f"Si la señal no supera tu umbral de riesgo, mantener HOLD es válido hasta nueva confirmación.\n"
        )

    async def get_price_info(self, user_id: str, context: Dict) -> str:
        snapshot = await self.build_market_snapshot(user_id, context)
        indicators = snapshot.get("indicators", {})
        return (
            f"📈 {snapshot.get('symbol', context.get('symbol', 'BTC/USDT'))}\n\n"
            f"Precio: {indicators.get('last_close', 'n/d')}\n"
            f"EMA20: {indicators.get('ema_20', 'n/d')}\n"
            f"EMA50: {indicators.get('ema_50', 'n/d')}\n"
            f"RSI: {indicators.get('rsi_14', 'n/d')}\n"
            f"ATR: {indicators.get('atr_14', 'n/d')}\n"
        )

    async def get_news_summary(self, context: Optional[Dict] = None) -> str:
        news = await self.market_service.get_crypto_news(limit=8)
        headlines = []
        positive_keywords = ["surge", "approval", "growth", "inflows", "bull", "record"]
        risk_keywords = ["hack", "lawsuit", "ban", "selloff", "liquidation", "outflows"]
        score = 0
        for item in news[:5]:
            title = item.get("title", "")
            lowered = title.lower()
            if any(word in lowered for word in positive_keywords):
                score += 1
            if any(word in lowered for word in risk_keywords):
                score -= 1
            headlines.append(f"- {title}")

        sentiment = "positivo" if score > 0 else "negativo" if score < 0 else "mixto"
        return (
            f"📰 Resumen de noticias por AegisIA\n\n"
            f"Sesgo agregado estimado: {sentiment}\n"
            f"Titulares recientes:\n" + "\n".join(headlines if headlines else ["- Sin noticias disponibles"]) +
            "\n\nUsa esto como filtro contextual, no como única señal de entrada."
        )

    async def get_balance_info(self, user_id: str) -> str:
        exchange, key_doc = await self._get_user_exchange(user_id)
        if not exchange or not key_doc:
            return "No hay exchanges conectados. Ve a Settings → Exchanges y conecta una API."
        balance = await self.exchange_service.get_balance(exchange)
        total = balance.get("total", {})
        top_assets = sorted(
            [(asset, amount) for asset, amount in total.items() if amount],
            key=lambda item: float(item[1]),
            reverse=True,
        )[:8]
        assets_text = "\n".join([f"- {asset}: {amount}" for asset, amount in top_assets]) or "- Sin balances relevantes"
        return (
            f"💰 Balance en {key_doc['exchange_id']}\n\n"
            f"Activos principales:\n{assets_text}"
        )

    async def recommend_bot_strategy(self, context: Dict) -> str:
        strategies = self.knowledge_base.get("trading_strategies", [])[:8]
        bullets = []
        for strategy in strategies:
            bullets.append(f"- {strategy.get('name')}: {strategy.get('core_logic')}")
        return (
            "🤖 Recomendaciones de estrategias por AegisIA\n\n" +
            "\n".join(bullets or ["- Grid Trading", "- Trend Following", "- Swing Trading", "- DCA"]) +
            "\n\nLa elección final depende de volatilidad, tendencia, liquidez y tu tolerancia al riesgo."
        )

    async def find_arbitrage_opportunities(self, user_id: str) -> str:
        opportunities = await self.arbitrage_service.find_arbitrage_opportunities(self.db, user_id)
        if not opportunities:
            return "⚡ No detecté oportunidades de arbitraje significativas ahora mismo o faltan exchanges conectados."
        top = opportunities[:5]
        lines = [
            f"- {opp['symbol']}: comprar en {opp['buy_exchange']} y vender en {opp['sell_exchange']} ({opp['profit_percentage']}%)"
            for opp in top
        ]
        return "⚡ Oportunidades de arbitraje\n\n" + "\n".join(lines)

    def explain_indicators(self, message_lower: str) -> str:
        indicators = self.knowledge_base.get("technical_indicators", [])
        if not indicators:
            return "Todavía no cargué el repositorio de indicadores."

        matches = [item for item in indicators if item["name"].lower() in message_lower]
        selected = matches or indicators[:15]
        lines = [
            (
                f"- {item['name']} ({item['category']}): "
                f"Reconocer: {item['how_to_identify']} "
                f"| Pistas: {item.get('recognition_clues', 'n/d')} "
                f"| Uso: {item['used_for']} "
                f"| Mejor caso: {item.get('best_use_cases', 'n/d')} "
                f"| Parámetros comunes: {item.get('common_settings', 'n/d')}"
            )
            for item in selected
        ]
        return "📚 Repositorio de indicadores AegisIA\n\n" + "\n".join(lines)

    def explain_strategies(self, message_lower: str) -> str:
        strategies = self.knowledge_base.get("trading_strategies", [])
        if not strategies:
            return "Todavía no cargué el repositorio de estrategias."

        filtered = [
            item for item in strategies
            if any(token in item.get("market", "").lower() for token in ["crypto", "fiat", "forex", "futures", "spot"])
        ]
        lines = []
        for item in filtered[:15]:
            lines.append(
                f"- {item['name']}: mercado={item['market']} | régimen={item.get('best_regime', 'n/d')} "
                f"| reconocer={item.get('recognition_signals', item['when_to_use'])} "
                f"| entrada={item.get('entry_model', 'n/d')} | salida={item.get('exit_model', 'n/d')} "
                f"| riesgo={item.get('risk_framework', 'n/d')}"
            )
        return "📘 Repositorio de estrategias AegisIA\n\n" + "\n".join(lines)

    def explain_source_repositories(self, message_lower: str) -> str:
        repositories = self.knowledge_base.get("source_repositories", [])
        if not repositories:
            return "Todavía no cargué los repositorios fuente."

        filtered = [
            repo for repo in repositories
            if any(token in repo.get("name", "").lower() or token in repo.get("aegisia_use", "").lower() for token in message_lower.split())
        ]
        selected = filtered or repositories
        lines = []
        for repo in selected[:10]:
            lines.append(
                f"- {repo['name']} [{repo['type']}]: foco={', '.join(repo.get('focus', []))} "
                f"| aprende={', '.join(repo.get('learn_objectives', []))} "
                f"| uso en AegisIA={repo.get('aegisia_use', 'n/d')} "
                f"| url={repo.get('url')}"
            )
        return "🗂️ Repositorios fuente entrenados en AegisIA\n\n" + "\n".join(lines)

    def explain_market_regimes(self, message_lower: str) -> str:
        playbooks = self.knowledge_base.get("market_regimes", [])
        if not playbooks:
            return "Todavía no cargué los playbooks de regímenes de mercado."

        matched = [
            playbook for playbook in playbooks
            if playbook.get("regime", "").replace("_", " ") in message_lower
            or any(token in message_lower for token in playbook.get("recognition", []))
        ]
        selected = matched or playbooks
        lines = []
        for item in selected[:8]:
            lines.append(
                f"- Régimen={item['regime']} | reconocer={', '.join(item.get('recognition', []))} "
                f"| indicadores={', '.join(item.get('indicators', []))} "
                f"| estrategias={', '.join(item.get('strategy_families', []))} "
                f"| ejecución={item.get('execution_notes', 'n/d')}"
            )
        return "🧭 Playbooks de mercado AegisIA\n\n" + "\n".join(lines)

    def general_response(self, memory_context: str) -> str:
        return (
            "👋 Soy AegisIA, tu asistente analítico de trading.\n\n"
            "Puedo ayudarte con:\n"
            "- Memoria persistente de conversaciones\n"
            "- Indicadores técnicos y cómo usarlos\n"
            "- Estrategias para crypto, fiat, spot y futures\n"
            "- Lectura de noticias y contexto de mercado\n"
            "- Análisis de balances, arbitraje y exchanges conectados\n"
            "- Propuestas de capital, apalancamiento y sesgo operativo\n\n"
            f"Memoria reciente:\n{memory_context}"
        )

    async def get_knowledge_overview(self) -> Dict:
        await self.load_knowledge()
        return {
            "brand": "AegisIA",
            "categories": {key: len(value) for key, value in self.knowledge_base.items()},
            "libraries": ["Stable-Baselines3", "FinRL", "vectorbt", "Freqtrade"],
            "datasets": ["indicators.json", "strategies.json", "source_repositories.json", "market_regimes.json"],
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }

