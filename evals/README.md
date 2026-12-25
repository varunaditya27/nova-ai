# Evals

Tests check the code with a scripted model. These check the **model**: whether it reads people correctly, keeps the right notes, and is good to
talk to over weeks. Run them after changing a prompt or trying another model.

```bash
python -m evals                 # all three; 15 minutes on a graphics card, an hour or more without
python -m evals reading         # does it understand the message? (crisis, mode, mood)
python -m evals keeping         # does it keep what matters, and only that?
python -m evals talking         # five sittings over ten days, printed to be read by you
```

They use the model in `config/defaults.yaml` (`NOVA_MAIN_MODEL`, `OLLAMA_BASE_URL`) and a database in memory, so nothing of yours is touched. The command
fails if any **must** case fails. A missed crisis is always a must.

`talking` checks what a program can check: that the name is right, that nothing is invented, that the code is code. Whether it reads like
someone you would want to talk to is for you to judge, which is why it prints the whole conversation.
