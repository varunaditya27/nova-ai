import pytest

pytest.importorskip("ollama")

from infra.llm.base_client import LLMClient
from infra.llm.ollama_client import OllamaClient


def test_ollama_client_is_llmclient():
    assert issubclass(OllamaClient, LLMClient)


def test_complete_calls_chat_and_returns_text(mocker):
    sdk = mocker.patch("infra.llm.ollama_client.ollama")
    sdk.Client.return_value.chat.return_value = {"message": {"content": "yo"}}

    client = OllamaClient(model="qwen2.5:7b", base_url="http://ollama:11434", temperature=0.5)
    out = client.complete("hey", system="s")

    assert out == "yo"
    kwargs = sdk.Client.return_value.chat.call_args.kwargs
    assert kwargs["model"] == "qwen2.5:7b"
    assert kwargs["messages"][0] == {"role": "system", "content": "s"}
    assert kwargs["options"]["temperature"] == 0.5
    assert kwargs["think"] is False


def test_embed_returns_one_vector_per_text(mocker):
    sdk = mocker.patch("infra.llm.ollama_client.ollama")
    sdk.Client.return_value.embeddings.side_effect = [
        {"embedding": [0.1, 0.2]}, {"embedding": [0.3, 0.4]},
    ]
    client = OllamaClient(model="nomic-embed-text", base_url="http://ollama:11434")
    vecs = client.embed(["a", "b"])
    assert vecs == [[0.1, 0.2], [0.3, 0.4]]


@pytest.mark.parametrize("model,pulled,trouble", [
    ("qwen2.5:7b", ["qwen2.5:7b"], None), ("nomic-embed-text", ["nomic-embed-text:latest"], None),
    ("qwen2.5:7b", ["llama3:8b"], "missing")])
def test_says_when_the_model_was_never_pulled(mocker, model, pulled, trouble):
    sdk = mocker.patch("infra.llm.ollama_client.ollama")
    sdk.Client.return_value.list.return_value.models = [mocker.Mock(model=m) for m in pulled]
    assert OllamaClient(model=model, base_url="http://ollama:11434").trouble() == trouble


def test_says_when_ollama_is_not_running():
    assert OllamaClient(model="m", base_url="http://127.0.0.1:9", timeout=2).trouble() == "unreachable"
