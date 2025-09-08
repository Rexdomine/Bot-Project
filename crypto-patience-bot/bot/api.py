# Gate.io API wrapper
import os
from dotenv import load_dotenv
from gate_api import ApiClient, Configuration, SpotApi

load_dotenv()

class GateAPI:
    def __init__(self, api_key=None, api_secret=None):
        if api_key is None:
            api_key = os.getenv("GATE_API_KEY")
        if api_secret is None:
            api_secret = os.getenv("GATE_API_SECRET")
        config = Configuration(key=api_key, secret=api_secret)
        self.client = ApiClient(config)
        self.spot_api = SpotApi(self.client)

    def get_balance(self, currency="USDT"):
        balances = self.spot_api.list_spot_accounts()
        for b in balances:
            if b.currency == currency:
                return float(b.available)
        return 0.0

    def get_price(self, symbol="BTC_USDT"):
        ticker = self.spot_api.list_tickers(currency_pair=symbol)[0]
        return float(ticker.last)

    def place_order(self, symbol, side, amount, order_type="market", price=None):
        # Minimums: 1.00 USDT for buy, 0.000001 BTC for sell
        if order_type == "limit" and price is not None:
            formatted_amount = f"{float(amount):.8f}"
            min_amount = 0.000001 if side == "sell" else 1.00
            if float(amount) < min_amount:
                raise ValueError(f"Trade amount too low. Minimum is {min_amount} for {side}.")
            order = {
                "currency_pair": symbol,
                "type": "limit",
                "account": "spot",
                "side": side,
                "amount": formatted_amount,
                "price": str(price),
                "time_in_force": "gtc"
            }
        elif order_type == "market":
            if side == "buy":
                min_amount = 1.00
                if float(amount) < min_amount:
                    raise ValueError("Trade amount too low. Minimum is 1.00 USDT for buy.")
                formatted_amount = f"{float(amount):.2f}"
            else:
                min_amount = 0.000001
                if float(amount) < min_amount:
                    raise ValueError("Trade amount too low. Minimum is 0.000001 BTC for sell.")
                formatted_amount = f"{float(amount):.8f}"
            order = {
                "currency_pair": symbol,
                "type": "market",
                "account": "spot",
                "side": side,
                "amount": formatted_amount,
                "time_in_force": "ioc"
            }
        else:
            raise ValueError("Unsupported order type")
        print("DEBUG: Order dict before Gate.io API call:", order)
        print("DEBUG: Gate.io SpotApi.create_order args:", self.spot_api, order)
        try:
            result = self.spot_api.create_order(order)
            print("DEBUG: Gate.io API response:", result)
            # If result is not a dict, convert to dict
            if hasattr(result, 'to_dict'):
                return result.to_dict()
            elif isinstance(result, dict):
                return result
            else:
                # fallback: try to convert to dict
                try:
                    return dict(result)
                except Exception:
                    return {"raw_result": str(result)}
        except Exception as e:
            print("DEBUG: Gate.io API Exception:", e)
            print("DEBUG: Order dict at error:", order)
            raise
