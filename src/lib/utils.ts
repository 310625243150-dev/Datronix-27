import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";
import { SITE_CONFIG } from "@/config/site";

export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs));
}

export interface CountdownBreakdown {
  days: number;
  hours: number;
  minutes: number;
  seconds: number;
  isPast: boolean;
}

export function getCountdownToSymposium(
  targetIso: string = SITE_CONFIG.symposiumDateIso,
  nowMs: number = Date.now(),
): CountdownBreakdown {
  const targetMs = new Date(targetIso).getTime();
  const diff = Math.max(0, targetMs - nowMs);

  if (Number.isNaN(targetMs) || diff === 0) {
    return {
      days: 0,
      hours: 0,
      minutes: 0,
      seconds: 0,
      isPast: !Number.isNaN(targetMs) && nowMs >= targetMs,
    };
  }

  const totalSeconds = Math.floor(diff / 1000);
  const days = Math.floor(totalSeconds / 86400);
  const hours = Math.floor((totalSeconds % 86400) / 3600);
  const minutes = Math.floor((totalSeconds % 3600) / 60);
  const seconds = totalSeconds % 60;

  return { days, hours, minutes, seconds, isPast: false };
}

export function formatIstDateTime(
  isoString: string,
  options?: Intl.DateTimeFormatOptions,
): string {
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) {
    return "TBA";
  }

  return new Intl.DateTimeFormat("en-IN", {
    timeZone: SITE_CONFIG.timeZone,
    dateStyle: "medium",
    timeStyle: "short",
    ...options,
  }).format(date);
}
