import asyncio
from types import SimpleNamespace

from fastapi.testclient import TestClient
from app.main import app, memory


class LoopBoundClient:
    loop = None
    closed = False
    fail = False

    async def arecall(self, **kwargs):
        if self.loop is None:
            self.loop = asyncio.get_running_loop()
        assert self.loop is asyncio.get_running_loop()
        if self.fail:
            raise RuntimeError("private provider details")
        return SimpleNamespace(results=[SimpleNamespace(text="unrelated example")])

    async def areflect(self, **kwargs):
        assert self.loop is asyncio.get_running_loop()
        return SimpleNamespace(text="example reflection")

    async def aretain(self, **kwargs):
        assert self.loop is asyncio.get_running_loop()
        return "test only"

    async def aclose(self):
        assert self.loop is asyncio.get_running_loop()
        self.closed = True


def test_worker_recall_and_shutdown(monkeypatch):
    fake = LoopBoundClient()
    monkeypatch.setattr(memory, "client", fake)
    monkeypatch.setattr(memory, "error", "")
    with TestClient(app) as client:
        assert memory.initialized
        for fail in [False, True, False]:
            fake.fail = fail
            result = client.post("/api/workflows/run", json={"inject_failure": False}).json()
            for step in result["executions"]:
                info = step["output"]["decision_context"]
                assert info["recall_status"] == ("error" if fail else "ok")
                assert info["retrieved"] == (0 if fail else 1)
                assert not step["memory_used"]
            assert "private provider details" not in memory.error
        assert client.post("/api/memory/reflect", json={"query": "Test reflection"}).json()["answer"] == "example reflection"
        assert memory.retain("test", "sample", {})["status"] == "retained"
    assert fake.closed and not memory.initialized
