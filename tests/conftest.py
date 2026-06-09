import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport

from app.main import app
from app import store


@pytest.fixture(autouse=True)
def reset_store():
    store.clear()
    yield
    store.clear()


@pytest_asyncio.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
