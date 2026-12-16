"""「弱い」テスト: 行カバレッジは100%になるが、境界値や戻り値をちゃんと確かめていない。"""
import pytest

from shop.pricing import member_discount_rate, shipping_fee, total


def test_shipping_fee_small_order():
    assert shipping_fee(1000) == 500


def test_shipping_fee_large_order():
    assert shipping_fee(10000) == 0


def test_shipping_fee_negative():
    with pytest.raises(ValueError):
        shipping_fee(-1)


def test_member_discount_rate():
    assert member_discount_rate("gold") > 0
    assert member_discount_rate("silver") > 0
    assert member_discount_rate("none") == 0


def test_total():
    assert total(10000, "gold") > 0
