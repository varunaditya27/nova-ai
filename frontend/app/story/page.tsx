"use client";

import { useState } from "react";
import { NOTES } from "@/lib/voice";
import { Page } from "@/components/ui/Page";
import { Tabs } from "@/components/ui/Tabs";
import { LifeChapters } from "@/components/story/LifeChapters";
import { LookBacks } from "@/components/story/LookBacks";
import { Weeks } from "@/components/story/Weeks";
import { Days } from "@/components/story/Days";
import { Firsts } from "@/components/story/Firsts";

type Tab = "chapters" | "weeks" | "lookbacks" | "days" | "firsts";

/** Our story: the same life, read by chapter, by week, by anniversary, by day, and by its firsts. */
export default function Story() {
  const [tab, setTab] = useState<Tab>("chapters");
  return (
    <Page
      title="Our story"
      note={NOTES.story}
      intro="I write up each week, and the longer chapters your life falls into. On anniversaries I look back. Everything here comes from what you told me."
      actions={
        <Tabs
          label="How to read our story"
          value={tab}
          onChange={setTab}
          items={[
            { value: "chapters", label: "Chapters" },
            { value: "weeks", label: "Weeks" },
            { value: "lookbacks", label: "Looking back" },
            { value: "days", label: "Days" },
            { value: "firsts", label: "Firsts" },
          ]}
        />
      }
    >
      {tab === "chapters" && <LifeChapters />}
      {tab === "weeks" && <Weeks />}
      {tab === "lookbacks" && <LookBacks />}
      {tab === "days" && <Days />}
      {tab === "firsts" && <Firsts />}
    </Page>
  );
}
