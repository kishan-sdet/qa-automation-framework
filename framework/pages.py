"""Page Object Model for https://www.saucedemo.com (a public demo shop)."""
from playwright.sync_api import Page, expect


class LoginPage:
    def __init__(self, page: Page, base_url: str):
        self.page = page
        self.base_url = base_url

    def open(self):
        self.page.goto(self.base_url)

    def login(self, username: str, password: str):
        self.page.fill("#user-name", username)
        self.page.fill("#password", password)
        self.page.click("#login-button")

    def error_text(self) -> str:
        return self.page.locator('[data-test="error"]').inner_text()


class InventoryPage:
    def __init__(self, page: Page):
        self.page = page

    def wait_until_loaded(self):
        expect(self.page.locator(".inventory_list")).to_be_visible()

    def item_count(self) -> int:
        return self.page.locator(".inventory_item").count()

    def add_to_cart(self, product_slug: str):
        self.page.click(f'[data-test="add-to-cart-{product_slug}"]')

    def cart_badge_count(self) -> int:
        badge = self.page.locator(".shopping_cart_badge")
        return int(badge.inner_text()) if badge.count() else 0

    def open_cart(self):
        self.page.click(".shopping_cart_link")


class CartPage:
    def __init__(self, page: Page):
        self.page = page

    def item_names(self) -> list:
        return self.page.locator(".cart_item .inventory_item_name").all_inner_texts()
