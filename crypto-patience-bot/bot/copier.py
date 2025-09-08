# Trade mirroring for subscribers

# Trade mirroring for subscribers

from bot.api import GateAPI

class TradeCopier:
    def __init__(self):
        # Store subscriber info: {user_id: {api_key, api_secret}}
        self.subscribers = {}

    def add_subscriber(self, user_id, api_key, api_secret):
        self.subscribers[user_id] = {
            "api_key": api_key,
            "api_secret": api_secret
        }
        print(f"Subscriber {user_id} added.")

    def remove_subscriber(self, user_id):
        if user_id in self.subscribers:
            del self.subscribers[user_id]
            print(f"Subscriber {user_id} removed.")

    def mirror_trade(self, trade):
        """
        trade: dict with keys 'type', 'price', 'amount', 'symbol', etc.
        Mirrors the trade for all subscribers using their API keys.
        """
        for user_id, creds in self.subscribers.items():
            try:
                user_api = GateAPI(creds["api_key"], creds["api_secret"])
                if trade["type"] == "buy":
                    user_api.place_order(trade["symbol"], "buy", trade["amount"])
                elif trade["type"] == "sell":
                    user_api.place_order(trade["symbol"], "sell", trade["amount"])
                print(f"Trade mirrored for {user_id}: {trade['type']} {trade['amount']} {trade['symbol']} at {trade['price']}")
            except Exception as e:
                print(f"Error mirroring trade for {user_id}: {e}")
