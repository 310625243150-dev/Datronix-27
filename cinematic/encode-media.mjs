import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";

const PUBLIC_OUT = path.resolve("public/assets/cinematic");
const RENDERS_DIR = path.resolve("cinematic/.renders");

function assertFfmpeg() {
  try {
    execFileSync("ffmpeg", ["-version"], { stdio: "ignore" });
  } catch {
    console.error(
      "ERROR: ffmpeg is not installed or not on PATH. Install FFmpeg before running encode-media.mjs.",
    );
    process.exit(1);
  }
}

function encodeVariant(variant, width, height, crfWebm, crfMp4) {
  const inputPattern = path.join(RENDERS_DIR, variant, "frame_%04d.png");
  if (!fs.existsSync(path.join(RENDERS_DIR, variant))) {
    throw new Error(`Missing rendered frame directory: ${path.join(RENDERS_DIR, variant)}`);
  }

  const webmOut = path.join(PUBLIC_OUT, `awakening-${variant}.webm`);
  const mp4Out = path.join(PUBLIC_OUT, `awakening-${variant}.mp4`);
  const posterOut = path.join(PUBLIC_OUT, `awakening-${variant}-poster.webp`);

  // VP9 WebM (muted, 30fps, constrained bitrate)
  execFileSync(
    "ffmpeg",
    [
      "-y",
      "-framerate", "30",
      "-i", inputPattern,
      "-vf", `scale=${width}:${height}:flags=lanczos`,
      "-c:v", "libvpx-vp9",
      "-crf", String(crfWebm),
      "-b:v", "0",
      "-pix_fmt", "yuv420p",
      "-an",
      webmOut,
    ],
    { stdio: "inherit" },
  );

  // H.264 MP4 fallback (faststart for progressive streaming)
  execFileSync(
    "ffmpeg",
    [
      "-y",
      "-framerate", "30",
      "-i", inputPattern,
      "-vf", `scale=${width}:${height}:flags=lanczos`,
      "-c:v", "libx264",
      "-preset", "slow",
      "-crf", String(crfMp4),
      "-pix_fmt", "yuv420p",
      "-movflags", "+faststart",
      "-an",
      mp4Out,
    ],
    { stdio: "inherit" },
  );

  // Matched final-frame WebP poster (frame 225)
  const finalFrame = path.join(RENDERS_DIR, variant, "frame_0225.png");
  execFileSync(
    "ffmpeg",
    ["-y", "-i", finalFrame, "-quality", "90", posterOut],
    { stdio: "inherit" },
  );
}

assertFfmpeg();
fs.mkdirSync(PUBLIC_OUT, { recursive: true });
encodeVariant("desktop", 1920, 1080, 26, 20);
encodeVariant("mobile", 720, 1280, 28, 22);
console.log("Encoded desktop and mobile cinematic assets into public/assets/cinematic/");
