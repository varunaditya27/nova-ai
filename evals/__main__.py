"""``python -m evals [recall] [reading] [keeping] [talking] [years]``: how the real model does. See README.md."""
from __future__ import annotations

import sys
import time

from evals import keeping, reading, recall, talking, years

SUITES = {"recall": recall, "reading": reading, "keeping": keeping, "talking": talking, "years": years}


def main(names: list[str]) -> int:
    unknown = set(names) - set(SUITES)
    if unknown:
        print(f"No such eval: {', '.join(unknown)}. There are: {', '.join(SUITES)}.")
        return 2
    failed_must = 0
    for name in names or SUITES:
        started, results = time.time(), []
        print(f"\n{name}\n{'-' * len(name)}")

        def report(kind, case, good, saw="", *, must=False, quiet=False, results=results) -> None:
            results.append((good, must))
            if not good or not quiet:
                shown = f"   [{saw}]" if saw and not good else ""
                print(f"  {'ok  ' if good else 'MUST' if must else 'miss'}  {kind}: {case}{shown}", flush=True)

        SUITES[name].run(report)
        failed_must += sum(must and not good for good, must in results)
        print(f"\n  {sum(good for good, _ in results)} of {len(results)} in {(time.time() - started) / 60:.0f} min")
    return 1 if failed_must else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
