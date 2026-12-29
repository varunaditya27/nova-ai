from config import load_config
from infra.llm import build_llm_clients


def test_one_model_reads_and_writes_at_two_temperatures():
    clients = build_llm_clients(load_config(env={"NOVA_MAIN_MODEL": "llama3.1:8b"}))
    assert set(clients) == {"system1", "system2", "embed"}
    assert clients["system1"]._model == clients["system2"]._model == "llama3.1:8b"
    assert clients["system1"]._temperature == 0.0 < clients["system2"]._temperature
