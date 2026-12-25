# Evals

Tests check the code with a scripted model. These check the **model**: whether it reads people correctly, keeps the right notes, and is good to
talk to over weeks. Run them after changing a prompt or trying another model.

```bash
python -m evals                 # all of them; about half an hour on a graphics card, hours without
python -m evals recall          # does the right memory come back, out of a year? (a minute)
python -m evals reading         # does it understand the message? (crisis, mode, mood)
python -m evals keeping         # does it keep what matters, and only that?
python -m evals talking         # five sittings over ten days, printed to be read by you
python -m evals years           # fourteen months, then the questions only somebody who was there could answer
```

They use the model in `config/defaults.yaml` (`NOVA_MAIN_MODEL`, `OLLAMA_BASE_URL`) and a database in memory, so nothing of yours is touched. The command
fails if any **must** case fails. A missed crisis is always a must.

`talking` checks what a program can check: that the name is right, that nothing is invented, that the code is code. Whether it reads like
someone you would want to talk to is for you to judge, which is why it prints the whole conversation.
