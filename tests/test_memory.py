import pytest

from app.services import memory_service


class FakeRedis:
    def __init__(self):
        self.values = {}

    async def get(self, key):
        return self.values.get(key)

    async def set(self, key, value, ex=None):
        self.values[key] = value
        self.expiry = ex

    async def delete(self, key):
        self.values.pop(key, None)


@pytest.mark.asyncio
async def test_booking_state_is_saved_loaded_and_cleared(monkeypatch):
    redis = FakeRedis()
    monkeypatch.setattr(memory_service, "redis_client", redis)
    state = {"name": "Ada Lovelace", "email": None}

    await memory_service.save_booking_state("session-1", state)
    assert await memory_service.get_booking_state("session-1") == state
    assert redis.expiry == 86400

    await memory_service.clear_booking_state("session-1")
    assert await memory_service.get_booking_state("session-1") is None
