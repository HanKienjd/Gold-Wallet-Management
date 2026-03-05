"""
services/pnl_calculator.py
Tính toán PNL (lãi/lỗ) dựa trên portfolio và giá hiện tại.
"""
from __future__ import annotations
from dataclasses import dataclass


@dataclass
class PositionPNL:
    gold_type: str
    total_weight: float     # chỉ
    avg_buy_price: float    # k/chỉ
    current_price: float    # k/chỉ
    total_cost: int         # VNĐ
    current_value: int      # VNĐ
    unrealized_pnl: int     # VNĐ
    pnl_percent: float      # %


@dataclass
class PortfolioPNL:
    positions: list[PositionPNL]
    total_cost: int
    total_value: int
    total_pnl: int
    total_pnl_percent: float


def calc_position_pnl(
    gold_type: str,
    total_weight: float,
    avg_buy_price: float,
    total_cost: int,
    current_price: float,
) -> PositionPNL:
    current_value   = int(current_price * total_weight * 1000)    # VNĐ
    unrealized_pnl  = current_value - total_cost
    pnl_percent     = (unrealized_pnl / total_cost * 100) if total_cost else 0.0

    return PositionPNL(
        gold_type      = gold_type,
        total_weight   = total_weight,
        avg_buy_price  = avg_buy_price,
        current_price  = current_price,
        total_cost     = total_cost,
        current_value  = current_value,
        unrealized_pnl = unrealized_pnl,
        pnl_percent    = pnl_percent,
    )


def calc_portfolio_pnl(positions: list[PositionPNL]) -> PortfolioPNL:
    total_cost  = sum(p.total_cost  for p in positions)
    total_value = sum(p.current_value for p in positions)
    total_pnl   = total_value - total_cost
    pnl_pct     = (total_pnl / total_cost * 100) if total_cost else 0.0

    return PortfolioPNL(
        positions          = positions,
        total_cost         = total_cost,
        total_value        = total_value,
        total_pnl          = total_pnl,
        total_pnl_percent  = pnl_pct,
    )


def calc_new_avg_price(
    current_weight: float,
    current_avg: float,
    buy_weight: float,
    buy_price: float,
) -> tuple[float, float]:
    """
    Sau khi mua thêm, tính lại avg_buy_price và total_weight.
    Returns: (new_avg_price, new_total_weight)
    """
    new_weight = current_weight + buy_weight
    if new_weight == 0:
        return 0.0, 0.0
    new_avg = (current_weight * current_avg + buy_weight * buy_price) / new_weight
    return round(new_avg, 2), round(new_weight, 4)


def calc_after_sell(
    current_weight: float,
    current_avg: float,
    current_cost: int,
    sell_weight: float,
    sell_price: float,
    fee: int,
) -> tuple[float, float, int, int]:
    """
    Sau khi bán, tính realized PNL và vị thế còn lại.
    Returns: (new_weight, new_avg, new_cost, realized_pnl)
    """
    realized_pnl  = int((sell_price - current_avg) * sell_weight * 1000) - fee
    new_weight    = round(current_weight - sell_weight, 4)
    cost_per_chi  = (current_cost / current_weight) if current_weight else 0
    new_cost      = int(cost_per_chi * new_weight)
    new_avg       = current_avg  # avg không đổi khi bán

    return new_weight, new_avg, new_cost, realized_pnl
