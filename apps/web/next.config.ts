import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Strict mode catches common React mistakes early in development.
  reactStrictMode: true,

  // Opt in to the stable App Router features.
  experimental: { cpus: 2 },

  // Configure allowed image domains when next/image is used (Phase 5+).
  images: {
    remotePatterns: [
      // Phase 5+: Add hotel and attraction image CDN domains here.
      // { protocol: "https", hostname: "images.example.com" },
    ],
  },

  // Expose environment variables to the browser.
  // Variables prefixed with NEXT_PUBLIC_ are automatically exposed;
  // this section is for server-only variables used in Server Components.
  env: {},
};

export default nextConfig;
