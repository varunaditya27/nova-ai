# Layer 7 — Goals & Accountability

What they are working toward, why, and how it is going, from ordinary talk. Nobody has to report anything.

**Code:** `backend/layer7_goals/`, called from `api/writers/goals.py`, `api/steps/noticing.py` and
`background/goal_staleness_job.py`.

<p align="center"><img src="diagrams/goals.svg" alt="A message that might be about a goal is read by the model with the goals Nova knows. It can start one, add why, what is in the way or what helps, tick a step, or end it. A goal nobody mentions goes quiet by itself and wakes when they mention it." width="100%"></p>

*Figure: how a goal is heard, kept up and let go.*

## Hearing it (`reader.py`)

A message that sounds like a goal, or is close in meaning to one Nova knows (or to one of its steps), is read by the
model together with the list of goals and steps. It says which goal the message is about, if any, and:

- progress, a setback, done, or dropped
- a step they have now done
- **why** they want it, **what is in the way**, **what helps**
- a date, which moves the deadline, and the number they aim for

A new goal needs to be stated as one. "I want to sleep for a week" is not. Two titles closer than 0.82 are the same
goal.

A new goal is broken into two to four steps and a habit or two by a second call (`steps.py`), using what they said is
hard about it.

## Keeping score (`progress.py`)

A step done moves the goal by its share; progress and setbacks by a little; a habit counts once a day or week and
keeps a streak. "I finished the resume" ends a step, not "Get an internship".

Fourteen days without a word and a goal is **at risk**; thirty and it is **paused**, under "Set aside". Mentioning it
wakes it. **Only the user completes or drops one:**
"I've stopped for now" pauses it, and it takes words of giving up to drop it.

## What a reply knows (`mentioning.py`)

The three goals the message is likeliest about are always in the brief, with why, what is in the way and since when,
what helps, and the last step done. Beside the message goes at most one line: be glad with them, notice the progress,
or for a setback, what got in the way before and what worked. With someone who feels bad about it, no advice.

## Decisions

- **The reason is the useful part.** A setback answered with what helped last time is help; "keep going!" is not.
- **Reading is generous, acting is not.** A cheap test lets a lot through to the model, which says "about nothing"
  most of the time.
