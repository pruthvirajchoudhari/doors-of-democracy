/**
 * Next.js Configuration.
 *
 * "standalone" output creates a self-contained build that doesn't need
 * node_modules at runtime. Useful for Docker deployments but works fine
 * for local dev too (npm run dev ignores this setting).
 */

/** @type {import('next').NextConfig} */
const nextConfig = {
  output: "standalone",
};

module.exports = nextConfig;
