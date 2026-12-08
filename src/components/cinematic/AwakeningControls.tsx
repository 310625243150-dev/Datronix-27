"use client";

import type { RefObject } from "react";
import { FastForward, RotateCcw, Volume2, VolumeX } from "lucide-react";

interface AwakeningControlsProps {
  isActive: boolean;
  isCrossfading?: boolean;
  canReplay: boolean;
  prefersReducedMotion: boolean;
  audioEnabled: boolean;
  audioSupported: boolean;
  showTelemetryDebug?: boolean;
  skipBtnRef: RefObject<HTMLButtonElement | null>;
  onSkip: () => void;
  onReplay: () => void;
  onToggleAudio: () => void;
}

/**
 * Accessible cinematic controls rendered cleanly inside The Core hero:
 * - Immediate Skip Intro & optional opt-in Sound button while Awakening is active.
 *   On mobile (< 1024px), clears Zone 1 institutional copy by anchoring in top safe area while
 *   FloatingNav is hidden, then yields smoothly once nav fades in during final crossfade.
 * - Discreet Replay Intro control after resolved live/fallback/skipped states.
 */
export function AwakeningControls({
  isActive,
  isCrossfading = false,
  canReplay,
  prefersReducedMotion,
  audioEnabled,
  audioSupported,
  showTelemetryDebug = false,
  skipBtnRef,
  onSkip,
  onReplay,
  onToggleAudio,
}: AwakeningControlsProps) {
  if (isActive) {
    return (
      <div
        data-testid="awakening-active-controls"
        className={`absolute top-[max(0.75rem,env(safe-area-inset-top))] right-3 z-40 flex items-center gap-2 transition-opacity duration-300 sm:right-6 lg:top-[max(5.75rem,calc(env(safe-area-inset-top)+5.2rem))] lg:right-[5%] ${
          isCrossfading
            ? "pointer-events-none opacity-0 lg:pointer-events-auto lg:opacity-100"
            : "pointer-events-auto opacity-100"
        }`}
      >
        {audioSupported ? (
          <button
            type="button"
            data-testid="awakening-audio-btn"
            aria-label={audioEnabled ? "Mute cinematic sound" : "Enable cinematic sound"}
            aria-pressed={audioEnabled}
            onClick={onToggleAudio}
            className="inline-flex min-h-[44px] min-w-[44px] items-center justify-center gap-2 rounded-full border border-[#D4AF37]/40 bg-[#241015]/75 px-3 py-2 font-[family-name:var(--font-space)] text-[11px] font-medium uppercase tracking-[0.14em] text-[#F5E6B8] backdrop-blur-md transition-colors hover:border-[#F5E6B8] hover:bg-[#241015] hover:text-[#FFF5ED]"
          >
            {audioEnabled ? (
              <Volume2 className="h-4 w-4 shrink-0 text-[#F5E6B8]" aria-hidden="true" />
            ) : (
              <VolumeX className="h-4 w-4 shrink-0 text-[#D4AF37]" aria-hidden="true" />
            )}
            <span className="hidden sm:inline">
              {audioEnabled ? "Mute cinematic sound" : "Enable cinematic sound"}
            </span>
          </button>
        ) : null}

        <button
          ref={skipBtnRef}
          type="button"
          data-testid="awakening-skip-btn"
          aria-label="Skip intro"
          aria-keyshortcuts="Escape"
          onClick={onSkip}
          className="inline-flex min-h-[44px] min-w-[44px] items-center justify-center gap-2 rounded-full border border-[#D4AF37]/55 bg-[#241015]/82 px-4 py-2 font-[family-name:var(--font-space)] text-[11px] font-medium uppercase tracking-[0.16em] text-[#FFF5ED] shadow-[0_6px_24px_rgba(0,0,0,0.55)] backdrop-blur-md transition-colors hover:border-[#F5E6B8] hover:bg-[#9B1B30]/75 hover:text-[#F5E6B8]"
        >
          <span>Skip intro</span>
          <FastForward className="h-3.5 w-3.5 shrink-0 text-[#F5E6B8]" aria-hidden="true" />
        </button>
      </div>
    );
  }

  if (!canReplay) {
    return null;
  }

  return (
    <div
      data-testid="awakening-replay-wrap"
      className={`pointer-events-auto absolute right-3 z-20 sm:right-6 lg:right-[5%] ${
        showTelemetryDebug
          ? "top-[max(4.4rem,calc(env(safe-area-inset-top)+4rem))] lg:top-auto lg:bottom-14"
          : "top-[max(4.4rem,calc(env(safe-area-inset-top)+4rem))] lg:top-auto lg:bottom-6"
      }`}
    >
      <button
        type="button"
        data-testid="awakening-replay-btn"
        aria-label={
          prefersReducedMotion
            ? "Replay intro (plays motion)"
            : "Replay intro"
        }
        onClick={onReplay}
        className="inline-flex min-h-[44px] min-w-[44px] items-center justify-center gap-1.5 rounded-full border border-[#D4AF37]/30 bg-[#241015]/65 px-3 py-1.5 font-[family-name:var(--font-space)] text-[10px] font-medium uppercase tracking-[0.14em] text-[#F5E6B8]/90 backdrop-blur-md transition-colors hover:border-[#F5E6B8]/75 hover:bg-[#241015]/90 hover:text-[#FFF5ED]"
      >
        <RotateCcw className="h-3.5 w-3.5 shrink-0 text-[#D4AF37]" aria-hidden="true" />
        <span className="hidden sm:inline">
          {prefersReducedMotion ? "Replay intro (motion)" : "Replay intro"}
        </span>
      </button>
    </div>
  );
}
