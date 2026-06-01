/** @type {import('next').NextConfig} */
const nextConfig = {
  async rewrites() {
    // In Docker: API is reachable at http://api:8000 (internal network)
    // In local dev: API is at http://localhost:8080
    const apiBase = process.env.INTERNAL_API_URL || "http://localhost:8080";
    return [
      {
        source: "/api/:path*",
        destination: `${apiBase}/api/:path*`,
      },
      {
        source: "/webhook/:path*",
        destination: `${apiBase}/webhook/:path*`,
      },
      {
        source: "/media/:path*",
        destination: `${apiBase}/media/:path*`,
      },
    ];
  },
};

module.exports = nextConfig;
