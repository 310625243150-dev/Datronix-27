let cachedWebglProbe: { available: boolean; renderer: string } | null = null;

export function probeWebGLCapabilities(): { available: boolean; renderer: string } {
  if (typeof window === "undefined") {
    return { available: false, renderer: "" };
  }
  if (cachedWebglProbe !== null) {
    return cachedWebglProbe;
  }

  try {
    const canvas = document.createElement("canvas");
    const gl = (canvas.getContext("webgl2", {
      powerPreference: "high-performance",
      failIfMajorPerformanceCaveat: false,
    }) ||
      canvas.getContext("webgl", {
        powerPreference: "high-performance",
        failIfMajorPerformanceCaveat: false,
      }) ||
      canvas.getContext("experimental-webgl")) as WebGLRenderingContext | WebGL2RenderingContext | null;

    if (!gl) {
      cachedWebglProbe = { available: false, renderer: "" };
      return cachedWebglProbe;
    }

    let renderer = "";
    try {
      const dbg = gl.getExtension("WEBGL_debug_renderer_info");
      if (dbg) {
        const unmasked = gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL);
        if (typeof unmasked === "string") renderer = unmasked;
      }
    } catch {
      // Ignore masked renderer extensions
    }

    try {
      gl.getExtension("WEBGL_lose_context")?.loseContext();
    } catch {
      // Ignore context release error
    }

    cachedWebglProbe = { available: true, renderer };
    return cachedWebglProbe;
  } catch {
    cachedWebglProbe = { available: false, renderer: "" };
    return cachedWebglProbe;
  }
}

export function isWebGLAvailable(): boolean {
  return probeWebGLCapabilities().available;
}

export function getWebGLRendererHint(): string {
  return probeWebGLCapabilities().renderer;
}

export function getPrefersReducedMotion(): boolean {
  if (typeof window === "undefined") {
    return false;
  }
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}
