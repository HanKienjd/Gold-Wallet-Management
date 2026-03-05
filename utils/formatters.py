"""
utils/formatters.py
Format số tiền, PNL, bảng báo cáo cho Telegram Markdown.
"""
from __future__ import annotations
from datetime import datetime


# ── Number formatting ────────────────────────────────────────────

def fmt_price(amount: float) -> str:
    """8550 → '8,550k'"""
    return f"{int(amount):,}k"


def fmt_vnd(amount: int) -> str:
    """1_500_000 → '+1,500,000đ' hoặc '-200,000đ'"""
    sign = "+" if amount >= 0 else ""
    return f"{sign}{amount:,}đ"


def fmt_pct(pct: float) -> str:
    """2.45 → '+2.45%' | -0.61 → '-0.61%'"""
    sign = "+" if pct >= 0 else ""
    return f"{sign}{pct:.2f}%"


def fmt_weight(w: float) -> str:
    """2.5 → '2.5 chỉ' | 2.0 → '2 chỉ'"""
    return f"{w:g} chỉ"


def pnl_arrow(amount: float) -> str:
    return "▲" if amount >= 0 else "▼"


def pnl_emoji(amount: float) -> str:
    return "✨" if amount > 0 else ("➖" if amount == 0 else "📉")


# ── Date formatting ──────────────────────────────────────────────

def fmt_datetime(iso: str) -> str:
    """ISO string → 'HH:MM DD/MM/YYYY'"""
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        return dt.strftime("%H:%M %d/%m/%Y")
    except Exception:
        return iso[:16]


def fmt_date(iso: str) -> str:
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        return dt.strftime("%d/%m")
    except Exception:
        return iso[:10]


# ── Message builders ─────────────────────────────────────────────

def build_price_message(prices: dict) -> str:
    now = datetime.now().strftime("%H:%M %d/%m/%Y")
    lines = [f"💹 *GIÁ VÀNG — {now}*\n"]

    icons = {"SJC": "🏅", "9999": "💍"}
    for gtype, data in prices.items():
        icon = icons.get(gtype, "🥇")
        lines.append(
            f"{icon} *{gtype}*\n"
            f"  Mua: `{fmt_price(data['buy'])}/chỉ`\n"
            f"  Bán: `{fmt_price(data['sell'])}/chỉ`\n"
            f"  _{data['source']}_"
        )
    return "\n".join(lines)


def build_trade_confirm(action: str, gold_type: str, weight: float,
                        price: int, fee: int) -> str:
    emoji  = "🟢" if action == "BUY" else "🔴"
    verb   = "MUA" if action == "BUY" else "BÁN"
    total  = int(weight * price * 1000 + fee) if action == "BUY" \
             else int(weight * price * 1000 - fee)
    return (
        f"{emoji} *{verb} THÀNH CÔNG*\n\n"
        f"Loại:     *{gold_type}*\n"
        f"Khối lượng: *{fmt_weight(weight)}*\n"
        f"Giá:      *{fmt_price(price)}/chỉ*\n"
        f"Phí:      `{fee:,}đ`\n"
        f"Tổng:     *{total:,}đ*"
    )


def build_pnl_message(portfolio_pnl) -> str:
    now = datetime.now().strftime("%H:%M %d/%m/%Y")
    lines = [f"📊 *BÁO CÁO VÍ VÀNG — {now}*\n"]

    icons = {"SJC": "🏅", "9999": "💍"}
    for pos in portfolio_pnl.positions:
        if pos.total_weight <= 0:
            continue
        icon = icons.get(pos.gold_type, "🥇")
        lines.append(
            f"{icon} *{pos.gold_type}*\n"
            f"  Số lượng:    `{fmt_weight(pos.total_weight)}`\n"
            f"  Giá TB mua:  `{fmt_price(pos.avg_buy_price)}/chỉ`\n"
            f"  Giá hiện tại:`{fmt_price(pos.current_price)}/chỉ`\n"
            f"  PNL:         *{fmt_vnd(pos.unrealized_pnl)}* "
            f"({fmt_pct(pos.pnl_percent)}) {pnl_arrow(pos.unrealized_pnl)}"
        )

    lines.append("━━━━━━━━━━━━━━━━")
    p = portfolio_pnl
    lines.append(
        f"💰 *TỔNG CỘNG*\n"
        f"  Đầu tư:      `{p.total_cost:,}đ`\n"
        f"  Hiện tại:    `{p.total_value:,}đ`\n"
        f"  Lãi/lỗ:      *{fmt_vnd(p.total_pnl)}* "
        f"({fmt_pct(p.total_pnl_percent)}) {pnl_emoji(p.total_pnl)}"
    )
    return "\n".join(lines)


def build_history_message(gold_type: str, history: list[dict]) -> str:
    lines = [f"📈 *Lịch sử giá {gold_type}* (gần nhất)\n"]
    lines.append("`Ngày     Mua      Bán`")
    lines.append("`──────────────────────`")
    for h in history:
        d = fmt_date(h["date"])
        lines.append(f"`{d:<8} {fmt_price(h['buy']):<8} {fmt_price(h['sell'])}`")
    return "\n".join(lines)


def build_trades_message(trades: list[dict]) -> str:
    if not trades:
        return "📭 Chưa có giao dịch nào."
    lines = ["📋 *LỊCH SỬ GIAO DỊCH*\n"]
    icons = {"BUY": "🟢", "SELL": "🔴"}
    for t in trades:
        icon = icons.get(t["action"], "⚪")
        lines.append(
            f"{icon} `{t['date']}` — *{t['gold_type']}*\n"
            f"   {t['action']} {fmt_weight(t['weight'])} @ {fmt_price(t['price'])}"
        )
    return "\n".join(lines)


def build_alerts_message(alerts: list[dict]) -> str:
    if not alerts:
        return "🔕 Không có alert nào đang bật."
    lines = ["🔔 *PRICE ALERTS ĐANG BẬT*\n"]
    for a in alerts:
        direction = "vượt" if a["alert_type"] == "ABOVE" else "xuống dưới"
        lines.append(
            f"  `[{a['short_id']}]` *{a['gold_type']}* — báo khi {direction} *{fmt_price(a['target_price'])}*"
        )
    lines.append("\nDùng `/delalert <id>` để xóa.")
    return "\n".join(lines)
