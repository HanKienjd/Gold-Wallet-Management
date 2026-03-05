# 🥇 Gold Wallet Bot

Telegram bot quản lý ví vàng SJC & Nhẫn 9999 với Notion làm database.

## Cấu trúc dự án

```
gold_bot/
├── main.py                    # Entry point
├── config.py                  # Cấu hình từ .env
├── requirements.txt
├── .env.example               # Copy → .env và điền giá trị
│
├── handlers/                  # Telegram command handlers
│   ├── price_handler.py       # /gia, /lichsu
│   ├── trade_handler.py       # /mua, /ban, /lichgd
│   ├── portfolio_handler.py   # /vi, /pnl
│   ├── alert_handler.py       # /alert, /alerts, /delalert
│   └── help_handler.py        # /start, /help
│
├── services/
│   ├── notion_client.py       # Notion API wrapper (CRUD)
│   ├── price_fetcher.py       # Scrape SJC, BTMC, PNJ
│   ├── pnl_calculator.py      # Tính lãi/lỗ
│   └── scheduler.py           # Cron job tự động
│
└── utils/
    ├── formatters.py          # Format số, build message
    └── parsers.py             # Parse args từ Telegram
```

## Setup (5 bước)

### 1. Tạo Telegram Bot
- Chat với [@BotFather](https://t.me/botfather) → `/newbot`
- Copy `BOT_TOKEN`

### 2. Tạo Notion Integration
- Vào https://www.notion.so/my-integrations → **New integration**
- Copy `Internal Integration Token` → đây là `NOTION_TOKEN`

### 3. Tạo 4 Databases trong Notion

Tạo 4 database với cấu trúc sau (xem chi tiết trong system design):

| Database | Các property chính |
|---|---|
| `Gold Prices` | date, gold_type (Select), buy_price, sell_price, source |
| `Trades` | trade_id (Title), gold_type, action, weight, price_per_chi, total_value, fee, trade_date, note |
| `Portfolio` | gold_type (Title), total_weight, avg_buy_price, total_cost |
| `Price Alerts` | alert_id (Title), gold_type, alert_type, target_price, is_active (Checkbox), triggered_at |

Sau đó:
- Mở từng DB → **Share** → **Invite** → chọn integration vừa tạo
- Copy **Database ID** từ URL: `notion.so/abc123...?v=...` → `abc123...` là ID

### 4. Cài đặt

```bash
cd gold_bot
python -m venv venv
source venv/bin/activate     # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# Mở .env và điền đầy đủ các giá trị
```

### 5. Chạy bot

```bash
python main.py
```

## Lệnh bot

| Lệnh | Mô tả |
|---|---|
| `/gia` | Giá vàng hiện tại |
| `/gia sjc` | Chỉ SJC |
| `/lichsu sjc 7` | Lịch sử 7 ngày |
| `/mua sjc 2 8550` | Mua 2 chỉ SJC @ 8,550k |
| `/ban 9999 1 8320` | Bán 1 chỉ 9999 @ 8,320k |
| `/lichgd` | Lịch sử giao dịch |
| `/vi` | Xem ví vàng |
| `/pnl` | Báo cáo lãi/lỗ |
| `/alert sjc above 8700` | Alert khi SJC > 8,700k |
| `/alerts` | Danh sách alerts |
| `/delalert <id>` | Xóa alert |

## Deploy lên Railway/Render

```bash
# Tạo Procfile
echo "worker: python main.py" > Procfile

# Push lên GitHub rồi connect với Railway/Render
# Set environment variables trong dashboard
```

## Lưu ý

- Giá đơn vị: **nghìn đồng/chỉ** (8,550 = 8,550,000đ/chỉ)
- Giá tự động fetch mỗi **30 phút** (có thể đổi trong `.env`)
- Portfolio cần tạo thủ công 2 dòng trong Notion (SJC + 9999) trước khi dùng
