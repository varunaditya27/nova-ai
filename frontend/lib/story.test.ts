import { describe, expect, it } from "vitest";
import { besides } from "./story";
import { toYou } from "./voice";

describe("the small print of a week", () => {
  it("says how it compared, what moved and what was new", () => {
    expect(
      besides({ compared: "lighter", goals_moved: ["They did it: Run 5 km"], new_topics: ["pottery", "Goa"] }, toYou),
    ).toEqual(["Lighter than the week before", "You did it: Run 5 km", "New in our conversations: pottery, Goa"]);
  });
  it("says nothing about an ordinary week", () => {
    expect(besides({ compared: "", goals_moved: [], new_topics: [] }, toYou)).toEqual([]);
  });
});
