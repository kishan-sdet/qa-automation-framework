import pytest

from framework import config
from framework.api_client import ApiClient
from framework.event_pipeline import EventPipeline


@pytest.fixture(scope="session")
def api():
    return ApiClient(config.API_BASE_URL, timeout=config.REQUEST_TIMEOUT)


@pytest.fixture()
def asset_db():
    return {
        "host-01": {"owner": "alice", "ip": "10.0.0.1"},
        "host-02": {"owner": "bob", "ip": "10.0.0.2"},
    }


@pytest.fixture()
def pipeline(asset_db):
    return EventPipeline(asset_db=asset_db)


@pytest.fixture()
def inventory_page(page):
    """A browser already logged in as the standard demo user."""
    from framework.pages import InventoryPage, LoginPage

    login = LoginPage(page, config.UI_BASE_URL)
    login.open()
    login.login("standard_user", "secret_sauce")
    inventory = InventoryPage(page)
    inventory.wait_until_loaded()
    return inventory
