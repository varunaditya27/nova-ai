"""Everything that touches the outside: Postgres (``db/``), Chroma (``vector_store/``), Ollama (``llm/``) and the speech
services (``speech.py``). No decisions here, and ``backend/`` never imports it: what a layer needs is handed to it."""
