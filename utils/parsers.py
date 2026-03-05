"""
utils/parsers.py
Parse và validate arguments từ Telegram commands.
"""
from __future__ import annotations
from config import GOLD_TYPES


class ParseError(ValueError):
    pass


def parse_gold_type(raw: str) -> str:
    """
    'sjc' | 'SJC' | '9999' | 'nhan' → 'SJC' | '9999'
    Raises ParseError nếu không nhận ra.
    """
    key = raw.strip().lower()
    if key not in GOLD_TYPES:
        raise ParseError(
            f"❌ Loại vàng không hợp lệ: `{raw}`\n"
            f"Dùng: `sjc` hoặc `9999`"
        )
    return GOLD_TYPES[key]


def parse_trade_args(args: list[str]) -> tuple[str, float, int]:
    """
    Parse args cho /mua hoặc /ban.
    Expected: [gold_type, weight, price]
    Returns: (gold_type, weight, price_in_k)
    """
    if len(args) < 3:
        raise ParseError(
            "❌ Thiếu tham số!\n"
            "Cú pháp: `/mua sjc 2 8550`\n"
            "  → Mua 2 chỉ SJC @ 8,550k/chỉ"
        )

    gold_type = parse_gold_type(args[0])

    try:
        weight = float(args[1].replace(",", "."))
        if weight <= 0:
            raise ValueError
    except ValueError:
        raise ParseError(f"❌ Khối lượng không hợp lệ: `{args[1]}`\nVí dụ: `2` hoặc `1.5`")

    try:
        price = int(args[2].replace(",", "").replace(".", ""))
        if price <= 0:
            raise ValueError
    except ValueError:
        raise ParseError(f"❌ Giá không hợp lệ: `{args[2]}`\nVí dụ: `8550`")

    return gold_type, weight, price


def parse_alert_args(args: list[str]) -> tuple[str, str, int]:
    """
    Parse args cho /alert.
    Expected: [gold_type, above|below, price]
    Returns: (gold_type, alert_type, target_price)
    """
    if len(args) < 3:
        raise ParseError(
            "❌ Thiếu tham số!\n"
            "Cú pháp: `/alert sjc above 8700`\n"
            "  → Báo khi SJC vượt 8,700k"
        )

    gold_type = parse_gold_type(args[0])

    direction = args[1].strip().lower()
    if direction not in ("above", "below", "tren", "duoi"):
        raise ParseError(
            f"❌ Hướng không hợp lệ: `{args[1]}`\n"
            f"Dùng: `above` (trên) hoặc `below` (dưới)"
        )
    alert_type = "ABOVE" if direction in ("above", "tren") else "BELOW"

    try:
        target = int(args[2].replace(",", "").replace(".", ""))
        if target <= 0:
            raise ValueError
    except ValueError:
        raise ParseError(f"❌ Giá mục tiêu không hợp lệ: `{args[2]}`")

    return gold_type, alert_type, target
