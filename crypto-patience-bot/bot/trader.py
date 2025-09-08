import os
from bot.copier import TradeCopier

# Bot configuration constants
SYMBOL = "BTC_USDT"
PROFIT_TARGET = 0.01  # 1% profit target
SLEEP_INTERVAL = 30   # seconds between price checks
REBUY_DIP = 0.01      # 1% dip to re-enter


import time
from bot.api import GateAPI
from bot.tracker import TradeTracker
from bot.strategy import calculate_next_trade_amount, calculate_profit, get_milestone
import time
import threading
from bot.api import GateAPI
from bot.tracker import TradeTracker

# Thread-safe log buffer and stop flag
bot_logs = []
bot_logs_lock = threading.Lock()
bot_stop_flag = threading.Event()

def log_bot(message):
    with bot_logs_lock:
        bot_logs.append(f"[{time.strftime('%H:%M:%S')}] {message}")
        # Keep only last 100 logs
        if len(bot_logs) > 100:
            bot_logs.pop(0)

def get_bot_logs():
    with bot_logs_lock:
        return list(bot_logs)

def stop_bot():
    bot_stop_flag.set()

def run_bot():
    api = GateAPI()
    tracker = TradeTracker()
    log_bot("Bot started. Running trading loop...")
    bot_stop_flag.clear()
def run_bot():
    api = GateAPI()
    tracker = TradeTracker()
    copier = TradeCopier()
    print("Bot started. Running trading loop...")

    # Example: Add a test subscriber (replace with real user management)
    # copier.add_subscriber("user1", "user_api_key", "user_api_secret")

    import sqlite3
    DB_PATH = "users.db"
    current_balance = api.get_balance("USDT")
    trade_count = 0

    # Get user-set trade amount from DB
    trade_amount = None
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("SELECT trade_amount FROM users WHERE username=?", (os.getenv('CURRENT_USER'),))
        row = c.fetchone()
        if row and row[0]:
            trade_amount = float(row[0])
        conn.close()
    except Exception:
        trade_amount = None

    while True:
        # Step 1: Use user-set trade amount if available, else compounded
        if trade_amount:
            next_trade_amount = trade_amount
            log_bot(f"Next trade amount (user-set): {next_trade_amount:.2f} USDT")
        else:
            next_trade_amount = calculate_next_trade_amount(current_balance, PROFIT_TARGET)
            log_bot(f"Next trade amount (compounded): {next_trade_amount:.2f} USDT")
        min_trade_amount = 1.0
        if current_balance < min_trade_amount:
            log_bot(f"Insufficient USDT balance to trade. Minimum required: {min_trade_amount} USDT.")
            time.sleep(60)
            continue

        # Step 2: Buy BTC at market price
        buy_price = api.get_price(SYMBOL)
        amount_to_buy = next_trade_amount / buy_price
        # Gate.io minimum is usually 0.0001 BTC, format to 6 decimals
        amount_to_buy = max(amount_to_buy, 0.0001)
        amount_to_buy = f"{amount_to_buy:.6f}"
        log_bot(f"Placing buy order: {amount_to_buy} BTC at {buy_price} USDT (using {next_trade_amount} USDT)")
        buy_order = None
        try:
            # Pass next_trade_amount (USDT) for market buy, not amount_to_buy (BTC)
            buy_order = api.place_order(SYMBOL, "buy", next_trade_amount)
            if buy_order and isinstance(buy_order, dict):
                summary = f"Buy filled: {buy_order.get('filled_amount', '?')} BTC at avg {buy_order.get('avg_deal_price', '?')} USDT (Order ID: {buy_order.get('id', '?')})"
                log_bot(summary)
            else:
                log_bot(f"Buy order placed: {buy_order}")
        except Exception as e:
            log_bot(f"Error placing buy order: {e}")
        if buy_order:
            # Only log trade if order is filled and has an ID
            order_id = buy_order.get('id') if isinstance(buy_order, dict) else getattr(buy_order, 'id', None)
            filled_amount = buy_order.get('filled_amount') if isinstance(buy_order, dict) else None
            if order_id and filled_amount:
                tracker.log_trade("buy", buy_price, filled_amount, username=os.getenv('CURRENT_USER'), extra={"order_id": order_id})
                log_bot(f"Trade logged: BUY {filled_amount} BTC at {buy_price} USDT (Order ID: {order_id})")
            else:
                log_bot(f"Buy order not logged: missing order_id or filled_amount. Raw order: {buy_order}")
        print(f"Bought {amount_to_buy} BTC at {buy_price} USDT")

        # Mirror buy trade for subscribers
        copier.mirror_trade({
            "type": "buy",
            "price": buy_price,
            "amount": amount_to_buy,
            "symbol": SYMBOL
        })

        # Step 3: Monitor for 1% gain to sell
        target_price = buy_price * (1 + PROFIT_TARGET)
        while True:
            current_price = api.get_price(SYMBOL)
            if current_price >= target_price:
                btc_balance = api.get_balance("BTC")
                sell_order = api.place_order(SYMBOL, "sell", btc_balance)
                profit = calculate_profit(buy_price, current_price, btc_balance)
                if sell_order and isinstance(sell_order, dict):
                    summary = f"Sell filled: {sell_order.get('filled_amount', '?')} BTC at avg {sell_order.get('avg_deal_price', '?')} USDT (Order ID: {sell_order.get('id', '?')})"
                    log_bot(summary)
                else:
                    log_bot(f"Sell order placed: {sell_order}")
                order_id = sell_order.get('id') if isinstance(sell_order, dict) else getattr(sell_order, 'id', None)
                filled_amount = sell_order.get('filled_amount') if isinstance(sell_order, dict) else None
                if order_id and filled_amount:
                    tracker.log_trade("sell", current_price, filled_amount, username=os.getenv('CURRENT_USER'), extra={"order_id": order_id, "profit": profit})
                    log_bot(f"Trade logged: SELL {filled_amount} BTC at {current_price} USDT (Order ID: {order_id})")
                else:
                    log_bot(f"Sell order not logged: missing order_id or filled_amount. Raw order: {sell_order}")
                print(f"Sold {btc_balance} BTC at {current_price} USDT (target reached). Profit: {profit:.2f} USDT")
                trade_count += 1
                current_balance += profit
                milestone = get_milestone(current_balance)
                if milestone:
                    print(f"🎉 Milestone reached: ${milestone}! Total trades: {trade_count}")

                # Mirror sell trade for subscribers
                copier.mirror_trade({
                    "type": "sell",
                    "price": current_price,
                    "amount": btc_balance,
                    "symbol": SYMBOL
                })
                break
            print(f"Waiting for target: {current_price:.2f} / {target_price:.2f}")
            time.sleep(SLEEP_INTERVAL)

        # Step 4: Wait for 1% dip to re-enter
        last_sell_price = current_price
        rebuy_price = last_sell_price * (1 - REBUY_DIP)
        while True:
            current_price = api.get_price(SYMBOL)
            if current_price <= rebuy_price:
                print(f"Rebuy condition met: {current_price:.2f} <= {rebuy_price:.2f}")
                break
            print(f"Waiting for dip: {current_price:.2f} / {rebuy_price:.2f}")
            time.sleep(SLEEP_INTERVAL)
