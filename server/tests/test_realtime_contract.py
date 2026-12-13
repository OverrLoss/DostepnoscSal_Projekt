"""Testy jednostkowe menedżera WebSocket: limit połączeń i równoległy broadcast."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from server.core.realtime import ConnectionManager


class DummyWebSocket:
    def __init__(self, fail: bool = False):
        self.fail = fail
        self.accepted = False
        self.closed = False
        self.close_code = None
        self.sent: list[str] = []

    async def accept(self):
        self.accepted = True

    async def close(self, code: int = 1000):
        self.closed = True
        self.close_code = code

    async def send_text(self, text: str):
        if self.fail:
            raise RuntimeError("polaczenie zerwane")
        self.sent.append(text)


class TestRealtimeManager(unittest.IsolatedAsyncioTestCase):
    async def test_broadcast_removes_dead_connections(self):
        manager = ConnectionManager()
        good = DummyWebSocket()
        dead = DummyWebSocket(fail=True)
        self.assertTrue(await manager.connect(good))
        self.assertTrue(await manager.connect(dead))

        await manager.broadcast("room.updated", {"room_id": "112"})

        self.assertEqual(len(good.sent), 1)
        self.assertIn("room.updated", good.sent[0])
        self.assertEqual(manager.active_connections, [good])

    async def test_connection_cap_rejects_extra_clients(self):
        manager = ConnectionManager(max_connections=1)
        first = DummyWebSocket()
        second = DummyWebSocket()
        self.assertTrue(await manager.connect(first))
        self.assertFalse(await manager.connect(second))
        self.assertTrue(second.closed)
        self.assertEqual(second.close_code, 1013)
        self.assertFalse(second.accepted)
        self.assertEqual(manager.active_connections, [first])

    async def test_disconnect_is_idempotent(self):
        manager = ConnectionManager()
        client = DummyWebSocket()
        await manager.connect(client)
        manager.disconnect(client)
        manager.disconnect(client)
        self.assertEqual(manager.active_connections, [])


if __name__ == "__main__":
    unittest.main()
