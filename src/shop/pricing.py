"""ネットショップの送料と割引を計算する小さなモジュール。"""

FREE_SHIPPING_THRESHOLD = 5000
SHIPPING_FEE = 500


def shipping_fee(subtotal: int) -> int:
    """小計が5000円以上なら送料無料、それ未満なら500円。"""
    if subtotal < 0:
        raise ValueError("subtotal must be >= 0")
    if subtotal >= FREE_SHIPPING_THRESHOLD:
        return 0
    return SHIPPING_FEE


def member_discount_rate(rank: str) -> float:
    """会員ランクごとの割引率。"""
    if rank == "gold":
        return 0.10
    if rank == "silver":
        return 0.05
    return 0.0


def total(subtotal: int, rank: str = "none") -> int:
    """割引後の小計に送料を足した支払額（1円未満は切り捨て）。"""
    discounted = int(subtotal * (1 - member_discount_rate(rank)))
    return discounted + shipping_fee(discounted)
