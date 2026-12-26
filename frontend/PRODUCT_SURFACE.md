# Nova AI — Product Surface

Every screen of the web app and the backend endpoints that feed it. All endpoints the app uses are
live; the routes are the single source of truth in `lib/nav.ts`. Full schemas:
[`docs/API_REFERENCE.md`](../docs/API_REFERENCE.md).

**Product spine:** one permanent conversation (Talk) that never accumulates widgets; every other
page is a separate lens over the same data. No "new chat", no folders.

**Identity: "kept" (full rationale in `frontend/BRAND.md`).** The brand is a journal: a bookplate stamp (`Mark`), a dog-eared corner (`.fold`/`.fold-sm`/`.fold-lg`, a clip-path with a folded flap) on buttons, cards and fields only, ruler-mark meters (`.ruler`), mono timestamps (`.stamp-text`) and a folded-corner pointer. Nothing is a pill. Editorial structure comes from rules, numbered chapters (`01 · The proof`) and Libre Baskerville display type. Buttons fill with ink from the left on hover; tabs are underlined. Nova speaks in the first person (`lib/voice.ts`) and has a body: the stamp has moods and leans toward your pointer, and every page carries a handwritten margin note. Shared brand layer (smooth scroll, grain, the pointer, drawn in `app/pointer.css`) lives in `components/brand/` and is mounted by `AppShell`.

**Design direction:** *the light follows your real day.* `data-light` (dawn / day / dusk / night) is
stamped on `<html>` from the local hour (`components/ThemeProvider.tsx`, no-flash inline script, manual
override in the sidebar). Flat tone steps instead of lines or shadows (shadows only on floating
sheets, menus and toasts), three typefaces (Libre Baskerville display, Literata body, IBM Plex Mono for
labels; Caveat only for Nova's margin notes), maroon accent with teal, green and amber for meaning. No chat
bubbles. Copy is plain language: no enum values, ISO timestamps, or decimals reach the screen (mapping
tables in `lib/*.ts`, each tested).

## Routes → endpoints

| Route | Screen | Endpoints |
|---|---|---|
| `/welcome` | The landing page (below). Shown once, reachable by address afterwards. No sidebar | none; the redirect on `/` reads `GET /home` |
| `/` | **Talk**: the conversation, replies as they arrive, what a reply brought back, read aloud, save, mark, forget an exchange, try again when it fails | `GET /messages`, `POST /chat/stream` (`POST /chat` when a stream breaks), `POST /voice`, `POST /voice/transcribe`, `GET /tools/pending`, `/messages/{id}/bookmark`, `/milestone`, `DELETE /messages/{id}` |
| Everywhere | A message from Nova arrives while the app is open; whether she can answer, and what is missing if not | `GET /proactive/stream`, `GET /health/ready` |
| Search (Ctrl/⌘K) | Jump to a page, find exact words, or search by meaning | `GET /messages/search`, `GET /memory/search` |
| `/today` | What is on Nova's mind, what is coming up | `GET /home`, `/proactive`, `/goals`, `/people`, `/tools/records/reminders` |
| `/story` | Chapters, weeks, days, firsts, looking back | `GET /longitudinal/*`, `/calendar`, `/museum` |
| `/keepsakes` | Moments that mattered, saved messages | `GET /milestones`, `/bookmarks` |
| `/memory` | What Nova knows and what used to be so, what she has noticed, and things that happened. Correct, tell, keep for good, let fade, forget now or on a day, with a receipt | `/knowledge/*`, `/memory/*` |
| `/people`, `/people/[id]` | The people in your life; put one right, or forget them | `/people/*` |
| `/goals`, `/goals/[id]` | Goals, steps and habits; why you want it, what gets in the way, what helps; what you set aside | `/goals/*` |
| `/errands` | Reminders and notes, by hand; what Nova did and when, and undo | `/tools/*` |
| `/us` | How well Nova knows you, how you like to talk | `GET /relationship`, `/sessions` |
| `/care` | Times Nova checked in on you, and who to call | `GET /safety/events` |
| `/privacy` | Nothing altered; check a receipt; when Nova may write first; take it all away, locked if you like, bring it back, erase it | `/memory/integrity`, `/memory/receipt`, `/settings`, `/export`, `/import`, `/wipe` |
| `/upkeep` | What Nova does by herself, when it last ran, do it now | `/admin/jobs` |

There is no sign-in. The Next server passes `/api/*` on, streams included, and refuses other sites (`lib/api/door.ts`).

## Landing page (`/welcome`)

**Motion identity** (the `motion-design` skill's *Premium* archetype): calm, elegant, nothing overshoots. One
entrance everywhere (`focusPull` in `lib/motion.ts`: slightly low, slightly small, out of focus, then settled), entrances
decelerate on `power4.out`, moves between states ease both ends, durations are 0.35 / 0.5 / 0.8 s. Every scene has a
main action, a supporting detail and a slow ambient layer. Nothing is `linear` except things tied directly to scroll.

**The opening is live, not a film** (`components/welcome/Hero.tsx`, `HeroLight.tsx`, `HeroRuler.tsx`, score in `heroScore.ts`): the hero is
a page in the light of the visitor's real hour. A window's light crosses it from first light and lands on "now" (the ruler along
the foot of the page, `lib/welcome/dayLight.ts`), the promise is set, one ink stroke is drawn under "remembers", there is a held
beat, then the stamp lands and everything it touches reacts in the same frame. About 3.4 s; any click, key, wheel or touch skips to
the end. The page is dog-eared at the top-right and lifts at the bottom-right corner as you leave. Under reduced motion it is a
static frame at the real hour. The only film left is the Growth scene's frames (`film/`).

**Scroll score**, in order (researched: no scroll-jacking, every pin has a clear release, no more than two pins, high-impact
transitions only at hand-offs, desktop choreography simplifies on small screens):

| Act | Behaviour |
|---|---|
| Opening | The ~3.4 s entrance above, in the room's real light. As you leave: the camera keeps pushing, the window's light travels on toward dusk, the copy lifts away (counter-motion) and the page lifts at its bottom-right corner (not on phones). No pin. The window's light leans a little with the pointer. |
| Ribbon | The four verbs drift; scrolling speeds it up and leans it. |
| The proof | Marks accumulate on a ruler as you scroll; the reply is read word by word. |
| The difference | Words come up in turn; the two cards move at different speeds (depth). |
| How it grows | **Pinned.** Scroll moves through four stages and the room's light goes dawn → night. Stacked on phones. |
| How it connects | Section opens from a card to full width; edges draw; points react to touch. |
| What it does | **Pinned, horizontal reel** of six moving pictures of real screens. Stacked on phones. |
| Privacy | Opens like the section above; try-it tamper chain. |
| Chapter rail | Right edge, wide screens: a marker rides a ruler as you scroll and shows the chapter you are in (its name stays up where there is a margin for it); it doubles as a contents list. |

Tooling: GSAP (ScrollTrigger, SplitText), Lenis smooth scroll (off for reduced motion), `motion/react`, Remotion (the Growth frames only). `prefers-reduced-motion`:
no smooth scroll, no pinning, no scrubbing, a static opening, content simply sits in its final state.

## Notes
- **One thread.** `GET /messages` returns the whole relationship, paginated by `before=<id>`; the UI
  navigates by search / jump / scroll-up, never long scrolling.
- **Never inject insights into the chat.** Echoes (memories Nova recalled for a reply) are the one
  allowed ambient element; they're small and dismissible.
- **Not loaded is not empty.** A page that could not read something says so and offers to try again. Only a real blank gets the
  empty state.
- **She talks to you, not about you.** Notes say "they" or your name; `useToYou` turns them round on every page.
- **Empty states are the product.** Day one has nothing to remember; every page is written for empty
  and grows richer with time.
- **Not built:** pictures and documents (no vision model and nowhere to keep them).
