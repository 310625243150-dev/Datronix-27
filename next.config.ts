import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  images: {
    formats: ["image/avif", "image/webp"],
  },
  async headers() {
    return [
      {
        // Only content-hashed production cinematic deliverables receive immutable long-lived caching
        source: "/assets/cinematic/:file(.*\\.[0-9a-f]{8}\\.(?:mp4|webp|webm|m4a))",
        headers: [
          {
            key: "Cache-Control",
            value: "public, max-age=31536000, immutable",
          },
        ],
      },
    ];
  },
};

export default nextConfig;
