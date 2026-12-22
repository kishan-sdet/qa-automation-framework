"""Central configuration. Override any value with an environment variable."""
import os

API_BASE_URL = os.getenv("API_BASE_URL", "https://jsonplaceholder.typicode.com")
UI_BASE_URL = os.getenv("UI_BASE_URL", "https://www.saucedemo.com")
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "10"))
