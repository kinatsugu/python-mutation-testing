"""「強い」テスト: 境界値・具体的な戻り値・エラーメッセージまで確かめる。"""
import pytest

from shop.pricing import member_discount_rate, shipping_fee, total


@pytest.mark.parametrize(
    ("subtotal", "expected"),
    [
        (0, 500),      # 0円はエラーではない（< と <= の取り違えを見抜く）
        (4999, 500),   # 無料ラインの1円手前
        (5000, 0),     # ちょうど無料ライン（>= と > の取り違えを見抜く）
        (10000, 0),
    ],
)
def test_shipping_fee(subtotal, expected):
    assert shipping_fee(subtotal) == expected


def test_shipping_fee_negative():
    with pytest.raises(ValueError, match=r"^subtotal must be >= 0$"):
        shipping_fee(-1)


@pytest.mark.parametrize(
    ("rank", "expected"),
    [("gold", 0.10), ("silver", 0.05), ("none", 0.0), ("bronze", 0.0)],
)
def test_member_discount_rate(rank, expected):
    assert member_discount_rate(rank) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("subtotal", "rank", "expected"),
    [
        (10000, "gold", 9000),     # 10%引きで9000円、送料無料
        (10000, "silver", 9500),
        (3000, "none", 3500),      # 送料500円が足される
        (5500, "gold", 4950 + 500),  # 割引後に5000円を下回ると送料がかかる
    ],
)
def test_total(subtotal, rank, expected):
    assert total(subtotal, rank) == expected


def test_total_default_rank():
    assert total(3000) == 3500
