import pytest

from framework import config
from framework.pages import CartPage, InventoryPage, LoginPage

pytestmark = pytest.mark.ui

BACKPACK = "sauce-labs-backpack"
BIKE_LIGHT = "sauce-labs-bike-light"


@pytest.mark.smoke
def test_valid_login_shows_products(inventory_page):
    assert inventory_page.item_count() == 6


def test_locked_out_user_sees_error(page):
    login = LoginPage(page, config.UI_BASE_URL)
    login.open()
    login.login("locked_out_user", "secret_sauce")
    assert "locked out" in login.error_text().lower()


def test_wrong_password_sees_error(page):
    login = LoginPage(page, config.UI_BASE_URL)
    login.open()
    login.login("standard_user", "wrong-password")
    assert "do not match" in login.error_text().lower()


def test_adding_items_updates_cart_badge(inventory_page):
    inventory_page.add_to_cart(BACKPACK)
    inventory_page.add_to_cart(BIKE_LIGHT)
    assert inventory_page.cart_badge_count() == 2


def test_added_items_appear_in_cart(inventory_page, page):
    inventory_page.add_to_cart(BACKPACK)
    inventory_page.open_cart()
    names = CartPage(page).item_names()
    assert names == ["Sauce Labs Backpack"]
