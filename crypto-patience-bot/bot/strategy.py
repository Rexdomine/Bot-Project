# Implements the 1% compounding strategy

def calculate_next_trade_amount(current_balance, profit_target=0.01):
    """
    Given the current balance, calculate the next trade amount to achieve the target profit.
    This assumes full reinvestment after each trade (compounding).
    """
    return current_balance * (1 + profit_target)

def calculate_profit(buy_price, sell_price, amount):
    """
    Calculate profit from a trade.
    """
    return (sell_price - buy_price) * amount

def get_milestone(current_balance, milestones=None):
    """
    Check if current balance has reached a milestone.
    Returns the milestone if reached, else None.
    """
    if milestones is None:
        milestones = [1000, 10000, 100000, 1000000]
    for m in milestones:
        if current_balance >= m:
            return m
    return None
