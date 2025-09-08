from bot.api import GateAPI

def main():
    api = GateAPI()
    print("USDT Balance:", api.get_balance("USDT"))
    print("BTC/USDT Price:", api.get_price("BTC_USDT"))
    # Uncomment below to test placing a market buy order (be careful, this will execute a real trade!)
    # order = api.place_order("BTC_USDT", "buy", 0.0001)
    # print("Order Result:", order)

if __name__ == "__main__":
    main()