<div align="center">

# Nova AI

**A companion that remembers you.**

A 13-layer cognitive architecture for long-term human–AI companionship: one conversation that accumulates
memory, emotional understanding and context across years. Runs entirely on your own machine.

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-API-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/Next.js-16-111111?style=flat-square&logo=nextdotjs&logoColor=white)](https://nextjs.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791?style=flat-square&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-vectors-800000?style=flat-square)](https://www.trychroma.com/)
[![Ollama](https://img.shields.io/badge/Ollama-local%20models-111111?style=flat-square)](https://ollama.com/)
[![License](https://img.shields.io/badge/License-MIT-006600?style=flat-square)](LICENSE)

<br/>

<img src="docs/images/welcome.jpg" alt="Nova's landing page: a page in the light of the visitor's real hour, a window's light falling on a ruler of the day marked 'now', the headline 'A companion that remembers you.' and the stamp mark." width="100%">

</div>

---

## What Nova is

Most conversational AI is stateless. It simulates continuity with long context windows and prompt injection, and
eventually it forgets, the emotional thread breaks, and the relationship resets.

Nova is built around continuity instead of prompts. It is not trying to imitate consciousness; it is trying to do
something concrete and measurable: **hold a psychologically coherent, emotionally aware, time-grounded
conversation with one person over a very long time.**

| Nova | |
|---|---|
| Remembers | Events, feelings, people and goals across months and years, and forgets low-value detail on purpose |
| Understands | Emotion and intent together, and what a person's stated feelings are not saying |
| Follows through | Tracks goals and habits, notices when they slip, and checks in without being asked |
| Knows when to stay quiet | Models how intrusive a message would be before sending one |
| Keeps you in control | Every memory can be read, corrected, or genuinely forgotten, with a signed receipt |
| Stays local | No cloud model and no API key; inference runs on your machine through Ollama |

<table>
<tr>
<td width="50%"><img src="docs/images/today.jpg" alt="The Today page: a greeting, a handwritten margin note from Nova, and cards about what is on Nova's mind." width="100%"></td>
<td width="50%"><img src="docs/images/goals.jpg" alt="The Goals page: a handwritten note from Nova, tabs for in progress, done and set aside, and goals with ruler-mark progress meters." width="100%"></td>
</tr>
<tr>
<td align="center"><sub><b>Today.</b> What Nova is holding for you, in its own voice.</sub></td>
<td align="center"><sub><b>Goals.</b> Progress as marks on a ruler; Nova adds goals it hears in conversation.</sub></td>
</tr>
</table>

---

## Quick start

**You need** [Docker](https://docs.docker.com/get-docker/) with Compose v2, [Ollama](https://ollama.com/download), and a computer that can
run `gemma4:e4b` (a 6.6 GB download): about 16 GB of memory and 14 GB of free disk. A graphics card makes it much faster.

```bash
git clone https://github.com/varunaditya27/nova-ai.git
cd nova-ai

ollama pull gemma4:e4b
ollama pull nomic-embed-text

docker compose -f docker/docker-compose.yml --profile app up -d
```

Open <http://localhost:3090>. The first visit lands on the welcome page; **Begin** starts the conversation. If something is
missing, Nova says what it is.

- **On Linux**, Ollama listens only to its own computer by default, which Docker is not part of. Start it with
  `OLLAMA_HOST=0.0.0.0` (and a firewall), or let Docker run it: add `--profile ollama` to the command above and set
  `OLLAMA_BASE_URL=http://ollama:11434` in `docker/.env`. The models are then downloaded for you.
- **deepseek-r1** reasons even when told not to unless Ollama runs with `OLLAMA_GO_TEMPLATE=1`; without it short replies come back empty.
- **gemma4:e4b on an 8 GB graphics card** keeps 2.8 GB of weights in ordinary memory. Running Ollama with
  `LLAMA_ARG_OVERRIDE_TENSOR=per_layer_token_embd.weight=CUDA0` moves 2.2 GB of it to the card.
- **Settings**: copy `docker/.env.example` to `docker/.env` for your time zone, the country whose helplines Nova should know, and
  the model.
- **Stop it** with the same command and `down`. Your data stays. Privacy, in the app, exports or erases it.

To work on the code, see [Development](#development).

---

## How a turn works

<p align="center"><img src="docs/diagrams/turn.svg" alt="One conversation turn. A crisis scan reads the message before anything else, and Layer 3 reads it a second time; either can replace the reply. Otherwise the message is perceived, read, matched with memories and answered in one model call, then checked and delivered. Notes are taken after the reply and feed the next turn." width="100%"></p>

<p align="center"><sub>One turn. A crisis is noticed before anything else runs; a request for a reminder skips the writing step; notes are taken once you have your answer.</sub></p>

One model call reads the message: emotion, intent, what kind of moment it is. One writes the reply, from a brief that holds who you are, what
is going on in your life, what came to mind, and what time it is for you. Afterwards one more reads the exchange and decides what is worth
keeping. It is all one local model.

### The 13 layers

<p align="center"><img src="docs/diagrams/layer-stack.svg" alt="The thirteen layers grouped into four bands for reading: perceive and remember, understand and respond, relate and act, reflect and protect." width="100%"></p>

*Figure: the thirteen layers, grouped for reading.*


| # | Layer | What it does |
|---|---|---|
| 1 | [Input Perception](docs/layer-1-architecture.md) | Your local time, the silence before a message, how it was typed. The model never sees a raw timestamp |
| 2 | [Memory](docs/layer-2-architecture.md) | Facts, moments and what is going on; recall that matches your mood; letting go of what stopped mattering |
| 3 | [Emotion & Reasoning](docs/layer-3-architecture.md) | What a message means, and what kind of moment it is |
| 4 | [Persona & Generation](docs/layer-4-architecture.md) | Who Nova is, and the reply |
| 5 | [Social Intelligence](docs/layer-5-architecture.md) | The people in your life |
| 6 | [Proactive Engagement](docs/layer-6-architecture.md) | Whether and when Nova writes first |
| 7 | [Goals & Accountability](docs/layer-7-architecture.md) | Goals heard in conversation, their steps, and habits |
| 8 | [Tools & Actions](docs/layer-8-architecture.md) | Reminders that arrive on time, and notes |
| 9 | [Output & Interaction](docs/layer-9-architecture.md) | How a reply looks, arrives and sounds |
| 10 | [Longitudinal Life](docs/layer-10-architecture.md) | Weeks, chapters and look-backs, written from what happened |
| 11 | [Safety & Crisis](docs/layer-11-architecture.md) | Noticing a crisis and answering it; checking every reply |
| 12 | [Privacy & Data](docs/layer-12-architecture.md) | Complete forgetting with a signed receipt, corrections, a copy you can lock, erase |
| 13 | [Onboarding & Cold Start](docs/layer-13-architecture.md) | The first few conversations |

The canonical description is [`docs/NOVA_AI_MASTER_ARCHITECTURE.md`](docs/NOVA_AI_MASTER_ARCHITECTURE.md).

---

## The web app

`frontend/` is a Next.js 16 app with 15 routes: the conversation, and lenses over the same data (today, our story,
keepsakes, memory, people, goals, errands, how we talk, care, privacy, upkeep). It is built around one idea,
that Nova **keeps** things, and it looks and sounds like it.

- **A journal, not a gadget.** The mark is a bookplate stamp with a dog-eared corner. Corners fold on buttons,
  cards and fields; meters are marks on a ruler; the cursor is a folded corner. No pills, sparkles or orbs. The
  palette (maroon, teal and green on warm paper) comes in four lights, dawn, day, dusk and night, that follow your
  real hour.
- **A character.** Nova speaks in the first person from one voice file, and its stamp has moods: it breathes,
  pulses while thinking, hops when a reply arrives, dozes off when you go quiet, and looks lost on a missing page.
  Every page carries a handwritten margin note.
- **A cinematic landing page.** The opening is live, not a video: a window's light crosses a page and lands on the
  visitor's real hour before the stamp is pressed, scored with GSAP, with a still, static version for anyone who
  prefers reduced motion. The "how it grows" scene scrubs frames rendered with Remotion.
- **Plain language.** Enum values, timestamps in ISO format and raw scores never reach the screen.
- **Accessible and tested.** Playwright runs whole journeys against the real backend, and axe checks on every page in all four lights.

More: [`frontend/README.md`](frontend/README.md), [`frontend/BRAND.md`](frontend/BRAND.md),
[`frontend/PRODUCT_SURFACE.md`](frontend/PRODUCT_SURFACE.md) (screens to endpoints), and [`film/`](film/README.md).

---

## Infrastructure

<p align="center"><img src="docs/diagrams/topology.svg" alt="Runtime topology: the web app talks to FastAPI over REST and server-sent events; for recall FastAPI has Ollama embed the query, asks Chroma for the nearest memory ids, then hydrates those rows from Postgres; Kokoro turns text into speech." width="100%"></p>

<p align="center"><sub>What talks to what. A recall is three hops: embed the query, ask Chroma for the nearest ids, hydrate the rows from Postgres (falling back to a scan if the index is cold).</sub></p>

| Part | Technology |
|---|---|
| API | FastAPI. Reference: [`docs/API_REFERENCE.md`](docs/API_REFERENCE.md) |
| Everything Nova keeps | PostgreSQL 16, SQLAlchemy 2, Alembic |
| Finding memories by meaning | ChromaDB: vectors and ids, never words. Optional |
| Models | Ollama: `gemma4:e4b` for everything it says and reads, `nomic-embed-text` for vectors |
| Speech | Kokoro reads aloud, `speaches` (faster-whisper) listens. Both optional |
| While you are away | Jobs inside the API process. What was missed while the computer was off is done at the next start |

The layers themselves use only the Python standard library and are handed everything they need.

---

## Status and limits

Nova is a personal project and a research platform, **not a hardened product**. Read this before you put real conversations into it.

- **One person, no sign-in.** Whoever can open the page is you. Everything is bound to this computer, and other websites are refused;
  keep it that way.
- **Not encrypted on disk.** Forgetting is complete and tampering shows, but the database is plain. Use disk encryption.
- **A small model.** It misreads things and now and then remembers one wrongly. Everything it keeps can be corrected on the Memory page. A larger
  model is one setting.
- **It takes a while.** A reply is two model calls: seconds on a graphics card, up to a minute on a processor alone.
- **English first.** It copes with mixed Hindi and English; crisis wording is only covered well in English.

### A note on safety

Nova is not a therapist, a doctor or an emergency service. Crisis detection is best effort (a list of warning phrases and the
model's own reading; either can replace the reply) and has not been clinically validated. If you
or someone near you is in danger, contact local emergency services. Nova gives helplines for India, the US and the UK (`NOVA_REGION`), and
the international directory anywhere else. The Care page lists the Indian ones; change them in `frontend/lib/care.ts`.

---

## Development

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.lock -e ".[dev]"
docker compose -f docker/docker-compose.yml up -d      # database, vector store, voice
bash scripts/run_local.sh                              # the backend, on :8000, reloading
cd frontend && npm ci && npm run dev                   # the web app, on http://localhost:3000
```

```bash
.venv/bin/ruff check . && .venv/bin/pytest             # backend: seconds, nothing else running
cd frontend && npm test                                # web logic
cd frontend && npm run build && npm run test:e2e       # journeys and accessibility, with a scripted model
.venv/bin/python -m evals                              # how the real model does (needs Ollama)
```

<p align="center"><img src="docs/diagrams/repo-layout.svg" alt="The repository's folders and what each one holds." width="80%"></p>

### Documentation

Start with [`docs/README.md`](docs/README.md), which lists every document, the layer names and the writing style.

- [`docs/NOVA_AI_MASTER_ARCHITECTURE.md`](docs/NOVA_AI_MASTER_ARCHITECTURE.md): the canonical map. Read first.
- `docs/layer-N-architecture.md`: one short page per layer: what it does, where it runs, and why.
- [`docs/API_REFERENCE.md`](docs/API_REFERENCE.md): every endpoint and schema.
- [`docs/PENDING_WORK.md`](docs/PENDING_WORK.md): what is still open. [`docs/POLISH_BACKLOG.md`](docs/POLISH_BACKLOG.md): what was found and fixed.
- [`CLAUDE.md`](CLAUDE.md): the working agreement for contributors and coding agents.

When code and a document disagree, the code wins; then the document gets fixed.

### Contributing

Issues and pull requests are welcome. Keep diffs small, add a test that goes through the running app (`tests/app/`)
rather than mocked steps, and update every document the change touches in the same commit. The
rules are in [`CLAUDE.md`](CLAUDE.md).

---

## Where this is going

Nova is also a research platform for longitudinal conversational intelligence: emotional continuity,
relationship-aware systems, narrative identity, memory decay, proactive companions and ethical companionship
design. Likely directions are multimodal input, wearables, passive context and emotionally adaptive voice, all
local-first.

The bet underneath it is that companionship may be one of the hardest problems in AI, because it needs a system
to get better at understanding one particular person over time.

---

<div align="center">

**Nova remembers. Nova adapts. Nova grows alongside you.**

Built by [Varun Aditya](https://github.com/varunaditya27) · [MIT License](LICENSE)

</div>
