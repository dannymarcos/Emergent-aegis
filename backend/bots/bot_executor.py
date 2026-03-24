import asyncio
import json
import logging
import math
import os
import statistics
import subprocess
from pathlib import Path
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


class BotExecutor:
    """Ejecutor y generador de señales para los 20 bots de usuario."""

    def __init__(self):
        backend_dir = Path(__file__).resolve().parent
        repo_backend_dir = backend_dir
        container_backend_dir = Path("/app/backend")

        self.bots_dir = container_backend_dir / "bots" / "user_bots"
        if not self.bots_dir.exists():
            self.bots_dir = repo_backend_dir / "user_bots"

        self.config_file = container_backend_dir / "bots" / "config" / "bot_config.json"
        if not self.config_file.exists():
            self.config_file = repo_backend_dir / "config" / "bot_config.json"

        self.logs_dir = Path("/var/log/bots")
        self.signals_dir = Path("/tmp")
        self.bots_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)

    def load_bot_config(self) -> Dict:
        if self.config_file.exists():
            with open(self.config_file) as f:
                return json.load(f)
        return {}

    def _compute_metrics(self, closes: List[float]) -> Dict:
        if not closes:
            return {
                "trend_pct": 0.0,
                "momentum_pct": 0.0,
                "range_pct": 0.0,
                "volatility_pct": 0.0,
                "price_vs_avg_pct": 0.0,
            }

        current = closes[-1]
        lookback = closes[-20] if len(closes) >= 20 else closes[0]
        sma_window = closes[-20:] if len(closes) >= 20 else closes
        sma = sum(sma_window) / max(len(sma_window), 1)
        returns = []
        for idx in range(1, len(closes)):
            previous = closes[idx - 1]
            if previous:
                returns.append((closes[idx] - previous) / previous)
        volatility = statistics.pstdev(returns[-20:]) if len(returns) >= 2 else 0.0
        high = max(sma_window)
        low = min(sma_window)
        trend_pct = ((current - lookback) / lookback) * 100 if lookback else 0.0
        momentum_pct = ((current - closes[-5]) / closes[-5]) * 100 if len(closes) >= 5 and closes[-5] else 0.0
        range_pct = ((high - low) / current) * 100 if current else 0.0
        price_vs_avg_pct = ((current - sma) / sma) * 100 if sma else 0.0
        return {
            "trend_pct": round(trend_pct, 4),
            "momentum_pct": round(momentum_pct, 4),
            "range_pct": round(range_pct, 4),
            "volatility_pct": round(volatility * 100, 4),
            "price_vs_avg_pct": round(price_vs_avg_pct, 4),
        }

    def _resolve_action(self, bot_id: str, metrics: Dict) -> Dict:
        trend = metrics["trend_pct"]
        momentum = metrics["momentum_pct"]
        range_pct = metrics["range_pct"]
        volatility = metrics["volatility_pct"]
        deviation = metrics["price_vs_avg_pct"]
        bot_number = int(bot_id.split("_")[-1]) if "_" in bot_id else 1

        action = "hold"
        reason = "Mercado sin ventaja estadística suficiente."
        confidence = 0.52

        if bot_number in {1, 2, 11, 15}:
            if deviation <= -1.2 or trend >= 1.0:
                action, reason, confidence = "buy", "Bot acumulativo detecta descuento/tendencia favorable.", 0.67
            elif deviation >= 1.5 and momentum < 0:
                action, reason, confidence = "sell", "Bot acumulativo detecta sobreextensión para reducir exposición.", 0.64
        elif bot_number in {3, 4, 8, 9, 10, 14, 16, 18}:
            if trend >= 1.4 and momentum >= 0.4:
                action, reason, confidence = "buy", "Bot de momentum confirma aceleración alcista.", 0.74
            elif trend <= -1.4 and momentum <= -0.4:
                action, reason, confidence = "sell", "Bot de momentum confirma aceleración bajista.", 0.74
        elif bot_number in {5, 7, 12, 17, 20}:
            if deviation <= -2.0 and range_pct >= 1.0:
                action, reason, confidence = "buy", "Bot de mean reversion detecta sobreventa dentro de rango operable.", 0.69
            elif deviation >= 2.0 and range_pct >= 1.0:
                action, reason, confidence = "sell", "Bot de mean reversion detecta sobrecompra dentro de rango operable.", 0.69
        elif bot_number in {6, 13, 19}:
            if volatility >= 2.0 and trend >= 0.8:
                action, reason, confidence = "buy", "Bot de volatilidad aprovecha expansión alcista.", 0.66
            elif volatility >= 2.0 and trend <= -0.8:
                action, reason, confidence = "sell", "Bot de volatilidad aprovecha expansión bajista.", 0.66

        return {
            "action": action,
            "reason": reason,
            "confidence": round(confidence, 2),
        }

    def build_signal(
        self,
        bot_id: str,
        exchange_id: str,
        symbol: str,
        market_type: str,
        leverage: int,
        bot_params: Dict,
        ticker: Dict,
        ohlcv: List[List[float]],
        learned_params: Optional[Dict] = None,
    ) -> Dict:
        closes = [float(candle[4]) for candle in ohlcv if len(candle) >= 5]
        metrics = self._compute_metrics(closes)
        decision = self._resolve_action(bot_id, metrics)
        learned_params = learned_params or {}
        threshold = float(learned_params.get("threshold") or 0.0)
        if threshold > 0:
            if abs(metrics.get("momentum_pct", 0.0)) < (threshold * 100):
                decision["action"] = "hold"
                decision["reason"] = "Filtro cuantitativo: momentum por debajo del umbral aprendido."
                decision["confidence"] = max(0.5, float(decision.get("confidence", 0.5)) - 0.08)
        current_price = float(ticker.get("last") or ticker.get("close") or closes[-1] if closes else 0.0)
        user_capital = float(bot_params.get("capital_usd") or bot_params.get("position_size_usd") or bot_params.get("amount_per_order") or 0.0)
        exposure = user_capital * (leverage if market_type == "futures" else 1)
        base_amount = round(exposure / current_price, 8) if current_price and exposure else 0.0
        history_limit = int(bot_params.get("history_limit") or 120)
        timeframe = bot_params.get("timeframe") or "1h"

        return {
            "action": decision["action"],
            "symbol": symbol,
            "exchange_id": exchange_id,
            "market_type": market_type,
            "leverage": leverage if market_type == "futures" else 1,
            "order_type": "market",
            "price": round(current_price, 8) if current_price else 0.0,
            "amount": base_amount,
            "capital_usd": round(user_capital, 2),
            "timeframe": timeframe,
            "history_limit": history_limit,
            "history_points": len(ohlcv),
            "confidence": decision["confidence"],
            "reason": decision["reason"],
            "metrics": metrics,
            "metadata": {
                "generated_by": bot_id,
                "libraries": ["Stable-Baselines3", "FinRL", "vectorbt", "Freqtrade"],
                "historical_closes": [round(price, 8) for price in closes[-min(len(closes), history_limit):]],
                "learned_params": learned_params,
            },
        }

    async def execute_bot(
        self,
        bot_id: str,
        user_id: str,
        exchange_id: str,
        symbol: str,
        market_type: str,
        leverage: int,
        session_token: str,
        bot_params: Dict,
        ticker: Optional[Dict] = None,
        ohlcv: Optional[List[List[float]]] = None,
        learned_params: Optional[Dict] = None,
    ) -> Optional[Dict]:
        """Genera una señal consistente para el bot usando datos reales del exchange."""
        try:
            ticker = ticker or {}
            ohlcv = ohlcv or []
            signal = self.build_signal(
                bot_id=bot_id,
                exchange_id=exchange_id,
                symbol=symbol,
                market_type=market_type,
                leverage=leverage,
                bot_params=bot_params,
                ticker=ticker,
                ohlcv=ohlcv,
                learned_params=learned_params,
            )

            log_payload = {
                "user_id": user_id,
                "session_token": session_token,
                "signal": signal,
            }
            log_file = self.logs_dir / f"{bot_id}.log"
            with open(log_file, "a") as log:
                log.write(json.dumps(log_payload, ensure_ascii=False) + "\n")

            signal_file = self.signals_dir / f"{bot_id}_signal.json"
            with open(signal_file, "w") as f:
                json.dump(signal, f, indent=2, ensure_ascii=False)

            return signal
        except Exception as e:
            logger.error(f"Error executing bot {bot_id}: {e}")
            return None

    def get_available_bots(self) -> list:
        bots = []
        config = self.load_bot_config()
        for i in range(1, 21):
            bot_id = f"bot_{i:02d}"
            bot_file = self.bots_dir / f"{bot_id}.mts"
            bots.append({
                "bot_id": bot_id,
                "name": config.get(bot_id, {}).get("name", f"Bot {i}"),
                "description": config.get(bot_id, {}).get("description", ""),
                "available": bot_file.exists(),
                "default_params": config.get(bot_id, {}).get("default_params", {}),
            })
        return bots

    def get_bot_catalog(self) -> list:
        bots = []
        config = self.load_bot_config()
        for i in range(1, 21):
            bot_id = f"bot_{i:02d}"
            bot_file = self.bots_dir / f"{bot_id}.mts"
            metadata = config.get(bot_id, {})
            bots.append({
                "bot_id": bot_id,
                "name": metadata.get("name", f"Bot {i}"),
                "description": metadata.get("description", ""),
                "available": bot_file.exists(),
                "default_params": metadata.get("default_params", {}),
                "library_stack": metadata.get("library_stack", []),
                "supported_market_types": metadata.get("supported_market_types", ["spot"]),
                "training": metadata.get("training", {}),
                "execution": metadata.get("execution", {}),
                "bot_path": str(bot_file),
            })
        return bots
