# Trade tracking and logging

import json
import time
import os

class TradeTracker:
    def __init__(self, log_file=None):
        # Always use absolute path for trade log file
        if log_file is None:
            base_dir = os.path.dirname(os.path.abspath(__file__))
            log_file = os.path.join(base_dir, "trades_log.json")
        self.log_file = log_file
        try:
            with open(self.log_file, "r") as f:
                self.trades = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            self.trades = []
            # Create the file if missing
            try:
                with open(self.log_file, "w") as f:
                    json.dump(self.trades, f)
            except Exception:
                pass

    def log_trade(self, trade_type, price, amount, username=None, timestamp=None, extra=None):
        if timestamp is None:
            timestamp = time.strftime('%Y-%m-%d %H:%M:%S')
        trade = {
            "type": trade_type,  # 'buy' or 'sell'
            "price": price,
            "amount": amount,
            "timestamp": timestamp
        }
        if username:
            trade["user"] = username
        if extra:
            trade.update(extra)
        self.trades.append(trade)
        self._save_to_file()
        print(f"Logged trade: {trade}")

    def _save_to_file(self):
        try:
            with open(self.log_file, "w") as f:
                json.dump(self.trades, f, indent=2)
        except Exception as e:
            print(f"Error saving trade log: {e}")

    def get_trades(self):
        return self.trades
