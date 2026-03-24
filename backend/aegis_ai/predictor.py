from datetime import datetime, timezone
from typing import Dict, List, Optional

from motor.motor_asyncio import AsyncIOMotorDatabase


class AegisPredictor:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db

    def score_news(self, news_items: List[Dict]) -> float:
        positive = ["approval", "growth", "surge", "bull", "inflow", "breakout", "adoption"]
        negative = ["hack", "ban", "lawsuit", "selloff", "liquidation", "outflow", "bear"]
        score = 0.0
        for item in news_items[:8]:
            title = (item.get("title") or "").lower()
            score += sum(1 for word in positive if word in title)
            score -= sum(1 for word in negative if word in title)
        return score

    def detect_regime(self, indicators: Dict, playbooks: List[Dict]) -> str:
        rsi = indicators.get("rsi_14", 50)
        ema20 = indicators.get("ema_20", 0)
        ema50 = indicators.get("ema_50", 0)
        atr = indicators.get("atr_14", 0)
        last_close = indicators.get("last_close", 0)

        if last_close and ema20 and ema50:
            if last_close >= ema20 >= ema50:
                return "tendencia"
            if abs(ema20 - ema50) / max(abs(last_close), 1) < 0.005 and 40 <= rsi <= 60:
                return "lateral"
        if atr and last_close and atr / max(last_close, 1) > 0.035:
            return "alta volatilidad"
        return playbooks[0]["regime"] if playbooks else "indefinido"

    def choose_strategy(self, regime: str, playbooks: List[Dict]) -> str:
        for playbook in playbooks:
            if playbook.get("regime", "").replace("_", " ") == regime:
                families = playbook.get("strategy_families", [])
                return families[0] if families else "Hold / Esperar"
        return "Hold / Esperar"

    async def refresh_learning_state(self) -> Dict:
        backtests = await self.db.aegisia_backtests.find({}, {"_id": 0}).sort("evaluated_at", -1).limit(200).to_list(200)
        trades = await self.db.trades.find({}, {"_id": 0}).sort("created_at", -1).limit(500).to_list(500)

        profitable = [t for t in trades if (t.get("profit_loss_usd") or 0) > 0]
        completed_backtests = [b for b in backtests if b.get("status") == "completed"]
        avg_backtest_pnl = sum(b.get("pnl_pct", 0) for b in completed_backtests) / len(completed_backtests) if completed_backtests else 0.0

        state = {
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "trade_count": len(trades),
            "profitable_trade_ratio": round(len(profitable) / len(trades), 4) if trades else 0.0,
            "backtest_count": len(completed_backtests),
            "avg_backtest_pnl_pct": round(avg_backtest_pnl, 2),
        }
        await self.db.aegisia_learning_state.update_one(
            {"model": "market_advisor"},
            {"$set": {"model": "market_advisor", **state}},
            upsert=True,
        )
        return state

    async def get_learning_state(self) -> Dict:
        state = await self.db.aegisia_learning_state.find_one({"model": "market_advisor"}, {"_id": 0})
        return state or await self.refresh_learning_state()

    async def predict(self, snapshot: Dict, news_items: List[Dict], playbooks: List[Dict]) -> Dict:
        indicators = snapshot.get("indicators", {})
        learning_state = await self.get_learning_state()
        rsi = indicators.get("rsi_14", 50)
        macd = indicators.get("macd", 0)
        macd_signal = indicators.get("macd_signal", 0)
        price = indicators.get("last_close", 0)
        ema20 = indicators.get("ema_20", price)
        ema50 = indicators.get("ema_50", price)
        news_score = self.score_news(news_items)
        regime = self.detect_regime(indicators, playbooks)
        strategy = self.choose_strategy(regime, playbooks)

        directional_score = 0.0
        if price and ema20 and ema50 and price > ema20 > ema50:
            directional_score += 2.0
        elif price and ema20 and ema50 and price < ema20 < ema50:
            directional_score -= 2.0
        if rsi < 35:
            directional_score += 1.0
        elif rsi > 68:
            directional_score -= 1.0
        if macd > macd_signal:
            directional_score += 1.0
        elif macd < macd_signal:
            directional_score -= 1.0
        directional_score += 0.25 * news_score
        directional_score += learning_state.get("avg_backtest_pnl_pct", 0) / 100.0

        if directional_score >= 1.5:
            action = "buy"
        elif directional_score <= -1.5:
            action = "sell"
        else:
            action = "hold"

        confidence = min(0.95, max(0.3, 0.5 + abs(directional_score) / 5))
        return {
            "action": action,
            "confidence": round(confidence, 2),
            "regime": regime,
            "strategy": strategy,
            "news_score": round(news_score, 2),
            "directional_score": round(directional_score, 2),
            "learning_state": learning_state,
        }
