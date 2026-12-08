export type AwakeningOrientation = "desktop" | "mobile";

export interface AwakeningVideoAsset {
  url: string;
  orientation: AwakeningOrientation;
  codec: "h264";
  mimeType: 'video/mp4; codecs="avc1.640029"';
  width: number;
  height: number;
  fps: number;
  frameCount: number;
  durationSec: number;
  sizeBytes: number;
  sha256: string;
}

export interface AwakeningPosterAsset {
  url: string;
  orientation: AwakeningOrientation;
  kind: "initial" | "final";
  width: number;
  height: number;
  format: "image/webp";
  sizeBytes: number;
  sha256: string;
}

export interface AwakeningAudioSource {
  url: string;
  codec: "opus" | "aac";
  mimeType: string;
  canPlayProbe: string;
  sizeBytes: number;
  sha256: string;
}

export const AWAKENING_STORAGE_KEY = "datronix:awakening:gate-b2:completed";

export const AWAKENING_LOADING_BUDGETS = {
  /** Maximum initial wait for first decodable frames before safe bypass */
  startupTimeoutMs: 2800,
  /** Maximum continuous playback stall before graceful fallback */
  stallTimeoutMs: 1500,
  /** Maximum wait after video ended for late WebGL readiness */
  webglHoldBudgetMs: 1800,
  /** Hard cap across entire eligible intro lifecycle */
  overallDeadlineMs: 12000,
  /** Seconds near the completion of the 7.50s handoff when live WebGL resumes continuous ticks (avoids D3D11 GPU decode+composer contention during 5.6s–7.4s) */
  webglWakeupTimeSec: 7.42,
} as const;

export const AWAKENING_TIMING = {
  version: "2.0.0-gate-b2",
  fps: 30,
  frameCount: 225,
  durationSec: 7.5,
  finalEncodedFrameTimestampSec: 224 / 30,
  acts: {
    spark: [0.0, 1.0] as const,
    convergence: [1.0, 2.4] as const,
    formation: [2.4, 3.8] as const,
    awakening: [3.8, 5.5] as const,
    revelation: [5.5, 7.5] as const,
  },
  handoff: {
    crossfadeStartSec: 6.8,
    crossfadeEndSec: 7.5,
    crossfadeDurationSec: 0.7,
    postEndRecoveryDurationSec: 0.7,
  },
  htmlRevealSec: {
    compositionSettle: [5.5, 6.2] as const,
    wordmark: [6.2, 6.8] as const,
    institutionAndTagline: [6.5, 7.0] as const,
    dateAndCountdown: [6.8, 7.3] as const,
    ctas: [7.0, 7.5] as const,
    nav: [7.0, 7.5] as const,
  },
} as const;

export const AWAKENING_CINEMATIC_MANIFEST = {
  version: "2.0.0-gate-b2",
  videos: {
    desktop: {
      url: "/assets/cinematic/awakening-desktop-opt.746d8bc0.mp4",
      orientation: "desktop",
      codec: "h264",
      mimeType: 'video/mp4; codecs="avc1.640029"',
      width: 1920,
      height: 1080,
      fps: 30,
      frameCount: 225,
      durationSec: 7.5,
      sizeBytes: 4_681_844,
      sha256: "746d8bc01ed47f9dcc013f13d5ffbea7c53116680755d2fb35cae3ea3d9b5c4e",
    },
    mobile: {
      url: "/assets/cinematic/awakening-mobile-opt.33ca24db.mp4",
      orientation: "mobile",
      codec: "h264",
      mimeType: 'video/mp4; codecs="avc1.640029"',
      width: 900,
      height: 1600,
      fps: 30,
      frameCount: 225,
      durationSec: 7.5,
      sizeBytes: 3_673_935,
      sha256: "33ca24db7230b13db648a7479ca3a0e7c1aae19f6c5f1c019436f2da55bd7e77",
    },
  } satisfies Record<AwakeningOrientation, AwakeningVideoAsset>,
  posters: {
    desktopInitial: {
      url: "/assets/cinematic/awakening-desktop-initial.ac967f3c.webp",
      orientation: "desktop",
      kind: "initial",
      width: 1920,
      height: 1080,
      format: "image/webp",
      sizeBytes: 3_776,
      sha256: "ac967f3c1985ed6aae0abad8874534ebd37f98c3c1ede25b3f983e76f3892d2a",
    },
    mobileInitial: {
      url: "/assets/cinematic/awakening-mobile-initial.0099c163.webp",
      orientation: "mobile",
      kind: "initial",
      width: 1080,
      height: 1920,
      format: "image/webp",
      sizeBytes: 3_776,
      sha256: "0099c1632c06ad4a3d861acd45e415d9d05fa361081400107debc43875d69643",
    },
    desktopFinal: {
      url: "/assets/cinematic/awakening-desktop-final.52864a47.webp",
      orientation: "desktop",
      kind: "final",
      width: 1920,
      height: 1080,
      format: "image/webp",
      sizeBytes: 215_776,
      sha256: "52864a47f75828b29777bb2fa4a40463f4a51f3b94decbf5850551e783f9002f",
    },
    mobileFinal: {
      url: "/assets/cinematic/awakening-mobile-final.7538979c.webp",
      orientation: "mobile",
      kind: "final",
      width: 1080,
      height: 1920,
      format: "image/webp",
      sizeBytes: 200_060,
      sha256: "7538979c494cf5516460977a40c31a21b6d44afc1fd48fa0ad733d96e814bc42",
    },
  } satisfies Record<string, AwakeningPosterAsset>,
  optionalAudio: {
    opus: {
      url: "/assets/cinematic/awakening-audio-opt.c1e387ec.webm",
      codec: "opus",
      mimeType: "audio/webm; codecs=opus",
      canPlayProbe: 'audio/webm; codecs="opus"',
      sizeBytes: 106_306,
      sha256: "c1e387ec74ccead7070daf4af60ff0f7c827dba899d91120a864952dc713fd0d",
    },
    aac: {
      url: "/assets/cinematic/awakening-audio-opt.0bc72508.m4a",
      codec: "aac",
      mimeType: "audio/mp4; codecs=mp4a.40.2",
      canPlayProbe: 'audio/mp4; codecs="mp4a.40.2"',
      sizeBytes: 90_812,
      sha256: "0bc725083e86e0b2edbf75d11f3b0c1a2c47718c1b1b8f3faeefe1063eaaec18",
    },
  } satisfies Record<string, AwakeningAudioSource>,
} as const;
