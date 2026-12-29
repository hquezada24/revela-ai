import type { NextConfig } from "next";
import { HIDDEN_SERVICES } from "./lib/launch";

const nextConfig: NextConfig = {
  // Services that are not launched yet: send visitors to the services page.
  // Temporary (307) so nothing caches it once a service launches.
  async redirects() {
    return HIDDEN_SERVICES.map((slug) => ({
      source: `/services/${slug}`,
      destination: "/services",
      permanent: false,
    }));
  },

  images: {
    remotePatterns: [
      {
        protocol: "https",
        hostname: "images.unsplash.com",
      },
      {
        protocol: "https",
        hostname: "example.com",
      },
      {
        protocol: "https",
        hostname: "**.r2.cloudflarestorage.com",
      },
      {
        protocol: "https",
        hostname: "**.r2.dev",
      },
    ],
  },
};

export default nextConfig;
