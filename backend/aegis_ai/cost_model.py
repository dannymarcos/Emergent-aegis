from dataclasses import dataclass
from typing import Dict


DEFAULT_EXCHANGE_COSTS: Dict[str, Dict[str, float]] = {
    "binance": {"maker_fee_pct": 0.10, "taker_fee_pct": 0.10, "funding_pct_8h": 0.01, "withdraw_pct": 0.02, "network_pct": 0.01, "slippage_pct": 0.03},
    "bybit": {"maker_fee_pct": 0.10, "taker_fee_pct": 0.10, "funding_pct_8h": 0.01, "withdraw_pct": 0.02, "network_pct": 0.01, "slippage_pct": 0.03},
    "okx": {"maker_fee_pct": 0.08, "taker_fee_pct": 0.10, "funding_pct_8h": 0.01, "withdraw_pct": 0.02, "network_pct": 0.01, "slippage_pct": 0.03},
    "kucoin": {"maker_fee_pct": 0.10, "taker_fee_pct": 0.10, "funding_pct_8h": 0.01, "withdraw_pct": 0.03, "network_pct": 0.01, "slippage_pct": 0.04},
}


@dataclass
class CostBreakdown:
    maker_fee_pct: float
    taker_fee_pct: float
    funding_pct_8h: float
    withdraw_pct: float
    network_pct: float
    slippage_pct: float

    @property
    def entry_exit_fee_pct(self) -> float:
        return self.taker_fee_pct * 2

    @property
    def total_roundtrip_cost_pct(self) -> float:
        return self.entry_exit_fee_pct + self.slippage_pct + self.withdraw_pct + self.network_pct


def get_exchange_costs(exchange_id: str) -> CostBreakdown:
    row = DEFAULT_EXCHANGE_COSTS.get(exchange_id.lower(), {
        "maker_fee_pct": 0.10,
        "taker_fee_pct": 0.10,
        "funding_pct_8h": 0.01,
        "withdraw_pct": 0.03,
        "network_pct": 0.01,
        "slippage_pct": 0.04,
    })
    return CostBreakdown(**row)


def estimate_reward(profit_pct: float, exchange_id: str, risk_penalty_pct: float = 0.0, overtrade_penalty_pct: float = 0.0) -> float:
    costs = get_exchange_costs(exchange_id)
    reward = profit_pct - costs.total_roundtrip_cost_pct - risk_penalty_pct - overtrade_penalty_pct
    return round(reward, 6)
