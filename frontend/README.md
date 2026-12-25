# Nova AI — Web App

Next.js 16 (App Router, Turbopack) · React 19 · Tailwind v4 · TanStack Query · motion · GSAP. Fifteen
routes, one permanent conversation and a set of lenses over the same data. Which screen uses which endpoint:
[`PRODUCT_SURFACE.md`](PRODUCT_SURFACE.md). Identity, voice and motion rules: [`BRAND.md`](BRAND.md).

## Run

Needs Node 20.9+ and the backend (see the [root README](../README.md#development)).

```bash
npm install
npm run dev          # http://localhost:3000
```

The browser only ever talks to this app. `app/api/[...path]/route.ts` passes `/api/*` on to the backend at `NOVA_API_URL` (default
`http://127.0.0.1:8000`), streams included, and refuses requests that come from another site or under a host name it does not know. Add names with
`NOVA_ALLOWED_HOSTS`.

## Check

```bash
npx tsc --noEmit && npm run lint && npm test
npm run build && npm run test:e2e
```

The end-to-end tests start what they need: the built app, and the real backend with a scripted model and a few weeks of history
(`tests/app/server.py`). They need Python with the backend installed (`PYTHON=../.venv/bin/python`). If the installed browser differs from the
one Playwright expects, set `PW_CHROMIUM=/path/to/chromium`.

## Layout

| Path | Holds |
|---|---|
| `app/` | One folder per route. `globals.css` holds the four light themes (dawn, day, dusk, night) as tokens, plus the fold, ruler and handwriting utilities. |
| `components/ui` | The design system: `Page`, `Sheet`, `Tabs`, `Button`, `States` (empty, loading, trouble), `Mark` (the stamp and its moods). |
| `components/brand` | Shared brand layer mounted by the shell: pointer (`app/pointer.css`), smooth scroll, margin notes (`Margin`), grain, motion helpers. |
| `components/shell`, `talk`, `memory`, `people`, `story`, `errands`, `privacy`, `welcome` | Feature components. |
| `lib/` | API client and types, TanStack hooks, `voice.ts` (every line Nova says), `companion/` (mood, pointer lean), `cursor/` (pure cursor logic) and the plain-language mapping tables (`people.ts`, `goals.ts`, `care.ts`, `upkeep.ts`, `errands.ts`, `story.ts`, `style.ts`, `time.ts`), most with a vitest file. |
| `e2e/` | Playwright specs: talking, memory, what is yours, pages, navigation, accessibility in four lights, welcome, cursor, character. |
| `public/film/` | The rendered Growth frames for `/welcome`; source and render script in [`../film`](../film). |
