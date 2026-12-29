"""Recall through a real Chroma server (started here when the ``chroma`` command is installed)."""
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest

from api.indexing import rebuild
from infra.vector_store import ChromaVectorStore

CHROMA = shutil.which("chroma") or str(Path(sys.executable).with_name("chroma"))
pytestmark = pytest.mark.skipif(not Path(CHROMA).exists(), reason="chroma is not installed")


@pytest.fixture(scope="module")
def chroma(tmp_path_factory):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = subprocess.Popen([CHROMA, "run", "--host", "127.0.0.1", "--port", str(port), "--path",
                               str(tmp_path_factory.mktemp("chroma"))], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(100):
        try:
            yield ChromaVectorStore("127.0.0.1", port)
            break
        except ValueError:
            time.sleep(0.2)
    server.terminate()
    server.wait()


def test_index_search_rebuild_and_forget(chroma, nova, say, client):
    say("we scattered nani's ashes in Rishikesh", notes={"moment": {
        "summary": "They scattered nani's ashes in Rishikesh", "topics": ["grief"], "importance": 4}})
    nova.vector_store = chroma                          # Chroma came up after the memory was made
    assert rebuild(nova) == 1 and rebuild(nova) == 0
    say("we also went rafting on the Ganga", days=1, notes={"moment": {
        "summary": "They went rafting on the Ganga", "topics": ["travel"], "importance": 2}})
    assert chroma.count("episodic") == 2
    turn = say("thinking about nani and the ashes in Rishikesh", days=9, session="s2")
    memory = turn.recalled_memories[0].memory
    assert memory.summary == "They scattered nani's ashes in Rishikesh"
    client.delete(f"/memory/{memory.memory_id}")
    assert chroma.count("episodic") == 1
    turn = say("thinking about nani and the ashes in Rishikesh", days=10, session="s3")
    assert all("ashes" not in m.memory.summary for m in turn.recalled_memories)
