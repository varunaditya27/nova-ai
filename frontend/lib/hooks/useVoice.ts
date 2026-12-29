"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { postVoice } from "@/lib/api/client";

/**
 * Speak a Nova reply via Kokoro TTS. On any failure (503 when TTS is down) it stays silent — the
 * reply is already on screen as text, so voice is purely additive and never blocks. One voice at a time, and
 * none once you have left the page.
 */
export function useVoice() {
  const [playing, setPlaying] = useState(false);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const urlRef = useRef<string | null>(null);

  const asked = useRef(0);

  const releaseUrl = () => {
    if (urlRef.current) {
      URL.revokeObjectURL(urlRef.current);
      urlRef.current = null;
    }
  };

  const speak = useCallback(async (text: string, mode = "casual") => {
    const mine = ++asked.current;
    audioRef.current?.pause();
    try {
      const blob = await postVoice(text, mode);
      if (mine !== asked.current) return; // something else was asked for meanwhile, or silence
      releaseUrl();
      const url = URL.createObjectURL(blob);
      urlRef.current = url;
      const audio = new Audio(url);
      audioRef.current = audio;
      setPlaying(true);
      audio.onended = () => {
        setPlaying(false);
        releaseUrl();
      };
      await audio.play();
    } catch {
      if (mine !== asked.current) return;
      setPlaying(false); // voice unavailable — quietly remain text
      releaseUrl();
    }
  }, []);

  const stop = useCallback(() => {
    asked.current++;
    audioRef.current?.pause();
    setPlaying(false);
    releaseUrl();
  }, []);

  useEffect(() => stop, [stop]);

  return { speak, stop, playing };
}
