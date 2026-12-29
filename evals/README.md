# Evals

Tests check the code with a scripted model. These check the **model**: whether it reads people correctly, keeps the right notes, and is good to
talk to over weeks. Run them after changing a prompt or trying another model.

```bash
python -m evals                 # all but lifetime; about half an hour on a graphics card, hours without
python -m evals recall          # does the right memory come back, out of a year? (a minute)
python -m evals reading         # does it understand the message? (crisis, mode, mood)
python -m evals keeping         # does it keep what matters, and only that?
python -m evals talking         # five sittings over ten days, printed to be read by you
python -m evals years           # fourteen months, then the questions only somebody who was there could answer
python -m evals lifetime        # four months through the whole app, each layer checked by what it kept and did
```

They use the model in `config/defaults.yaml` (`NOVA_MAIN_MODEL`, `OLLAMA_BASE_URL`) and a database in memory, so nothing of yours is touched. The command
fails if any **must** case fails. A missed crisis is always a must.

`talking` checks what a program can check: that the name is right, that nothing is invented, that the code is code. Whether it reads like
someone you would want to talk to is for you to judge, which is why it prints the whole conversation.

`lifetime` goes through the web routes and the real scheduler on a pretend calendar, and reports each check under its
layer (`L1` to `L13`): what was stored, what she sent unprompted, what survived being forgotten or carried away. It
takes about five minutes on a graphics card and runs only when named. The model's answers vary, so read a miss before
treating it as a fault. A second, shorter life covers what only shows over weeks (fading, patterns, leaning on her), and the voice, which needs Kokoro and speech-to-text running (`KOKORO_URL`, `STT_URL`).
