import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from motor.motor_asyncio import AsyncIOMotorDatabase

from exchange_service import ExchangeService
from encryption import decrypt_data

logger = logging.getLogger(__name__)

DEFAULT_SYMBOLS = ['BTC/USDT', 'ETH/USDT', 'BNB/USDT', 'SOL/USDT', 'XRP/USDT']


class ArbitrageService:
    """Service for detecting arbitrage opportunities across user exchanges."""

    def __init__(self):
        self.exchange_service = ExchangeService()

    @staticmethod
    def _best_level_total(levels: List[List[float]], limit: int = 5) -> Dict[str, float]:
        total_notional = 0.0
        total_qty = 0.0
        for level in (levels or [])[:limit]:
            if len(level) < 2:
                continue
            price = float(level[0] or 0)
            qty = float(level[1] or 0)
            if price <= 0 or qty <= 0:
                continue
            total_notional += price * qty
            total_qty += qty
        avg_price = (total_notional / total_qty) if total_qty > 0 else 0.0
        return {
            "avg_price": avg_price,
            "qty": total_qty,
            "notional": total_notional,
        }

    @staticmethod
    def _extract_base(symbol: str) -> str:
        if "/" in symbol:
            return symbol.split("/")[0]
        return symbol

    def _build_opportunity(
        self,
        symbol: str,
        buy_exchange: str,
        sell_exchange: str,
        buy_price: float,
        sell_price: float,
        buy_book: Optional[Dict[str, Any]],
        sell_book: Optional[Dict[str, Any]],
        trading_fee_pct: float,
        transfer_fee_pct: float,
        slippage_pct: float,
        min_spread_pct: float,
    ) -> Optional[Dict[str, Any]]:
        if buy_price <= 0 or sell_price <= 0 or sell_price <= buy_price:
            return None

        spread_pct = ((sell_price - buy_price) / buy_price) * 100
        if spread_pct < min_spread_pct:
            return None

        ask_depth = self._best_level_total((buy_book or {}).get("asks", []), limit=5)
        bid_depth = self._best_level_total((sell_book or {}).get("bids", []), limit=5)
        executable_qty = max(min(ask_depth["qty"], bid_depth["qty"]), 0.0)

        gross_roi_pct = spread_pct
        costs_pct = (trading_fee_pct * 2) + transfer_fee_pct + slippage_pct
        net_roi_pct = gross_roi_pct - costs_pct
        if net_roi_pct <= 0:
            return None

        executable_notional = 0.0
        if executable_qty > 0:
            executable_notional = executable_qty * buy_price

        return {
            "symbol": symbol,
            "buy_exchange": buy_exchange,
            "sell_exchange": sell_exchange,
            "buy_price": round(buy_price, 8),
            "sell_price": round(sell_price, 8),
            "spread_percentage": round(spread_pct, 4),
            "estimated_costs_percentage": round(costs_pct, 4),
            "profit_percentage": round(net_roi_pct, 4),
            "gross_profit_percentage": round(gross_roi_pct, 4),
            "executable_qty_base": round(executable_qty, 8),
            "executable_notional_quote": round(executable_notional, 2),
            "assumptions": {
                "trading_fee_pct_per_leg": trading_fee_pct,
                "transfer_fee_pct": transfer_fee_pct,
                "slippage_pct": slippage_pct,
                "min_spread_pct": min_spread_pct,
            },
            "execution_plan": {
                "step_1": f"Comprar {symbol} en {buy_exchange}",
                "step_2": f"Transferir {self._extract_base(symbol)} de {buy_exchange} a {sell_exchange}",
                "step_3": f"Vender {symbol} en {sell_exchange}",
                "step_4": "Verificar settlement y recalcular ROI real",
            },
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    async def find_arbitrage_opportunities(
        self,
        db: AsyncIOMotorDatabase,
        user_id: str,
        symbols: Optional[List[str]] = None,
        trading_fee_pct: float = 0.1,
        transfer_fee_pct: float = 0.05,
        slippage_pct: float = 0.05,
        min_spread_pct: float = 0.5,
    ) -> List[Dict[str, Any]]:
        """Find net-profitable arbitrage opportunities across user's connected exchanges."""
        opportunities: List[Dict[str, Any]] = []

        try:
            exchange_keys = await db.exchange_api_keys.find(
                {"user_id": user_id, "is_connected": True},
                {"_id": 0}
            ).to_list(100)

            if len(exchange_keys) < 2:
                return opportunities

            symbols = symbols or DEFAULT_SYMBOLS

            exchanges: Dict[str, Any] = {}
            for key_doc in exchange_keys:
                try:
                    exchange = await self.exchange_service.initialize_exchange(
                        exchange_id=key_doc['exchange_id'],
                        api_key=key_doc['api_key'],
                        api_secret=decrypt_data(key_doc['api_secret_encrypted']),
                        api_passphrase=decrypt_data(key_doc['api_passphrase_encrypted']) if key_doc.get('api_passphrase_encrypted') else None,
                        testnet=key_doc.get('testnet', False)
                    )
                    exchanges[key_doc['exchange_id']] = exchange
                except Exception as exc:
                    logger.error(f"Failed to initialize {key_doc['exchange_id']}: {exc}")

            for symbol in symbols:
                prices: Dict[str, float] = {}
                books: Dict[str, Dict[str, Any]] = {}

                for exchange_id, exchange in exchanges.items():
                    try:
                        ticker = await self.exchange_service.get_ticker(exchange, symbol)
                        book = await self.exchange_service.get_order_book(exchange, symbol)
                        last = float((ticker or {}).get('last') or 0)
                        if last > 0:
                            prices[exchange_id] = last
                            books[exchange_id] = book or {}
                    except Exception as exc:
                        logger.debug(f"Failed to fetch {symbol} from {exchange_id}: {exc}")

                if len(prices) < 2:
                    continue

                min_exchange = min(prices, key=prices.get)
                max_exchange = max(prices, key=prices.get)

                opp = self._build_opportunity(
                    symbol=symbol,
                    buy_exchange=min_exchange,
                    sell_exchange=max_exchange,
                    buy_price=prices[min_exchange],
                    sell_price=prices[max_exchange],
                    buy_book=books.get(min_exchange),
                    sell_book=books.get(max_exchange),
                    trading_fee_pct=float(trading_fee_pct),
                    transfer_fee_pct=float(transfer_fee_pct),
                    slippage_pct=float(slippage_pct),
                    min_spread_pct=float(min_spread_pct),
                )
                if opp:
                    opportunities.append(opp)

        except Exception as exc:
            logger.error(f"Failed to find arbitrage opportunities: {exc}")

        opportunities.sort(key=lambda x: x.get('profit_percentage', 0), reverse=True)
        return opportunities
