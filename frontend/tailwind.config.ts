/**
 * Tailwind CSS Configuration - Custom civic design system.
 *
 * Color palette rationale:
 * - civic-local (green #10b981): Municipal/ward level - green = local, grounded
 * - civic-state (blue #3b82f6): State assembly level - blue = institutional
 * - civic-national (purple #8b5cf6): Parliament level - purple = authority
 * - civic-accent (amber #f59e0b): Interactive elements, highlights, CTAs
 * - civic-black/white: High contrast base for data readability
 * - civic-dim: Muted background for progress bars and inactive elements
 *
 * Fonts:
 * - Inter: Clean sans-serif for body text, headings, descriptions
 * - JetBrains Mono: Monospace for data labels, coordinates, status text
 */

import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        civic: {
          black: "#0a0a0a",     // Page background
          white: "#fafafa",     // Primary text, GPS button
          gray: "#6b7280",      // Secondary text
          accent: "#f59e0b",    // Amber - interactive highlights, active states
          local: "#10b981",     // Green - ward/municipal tier
          state: "#3b82f6",     // Blue - state assembly tier
          national: "#8b5cf6",  // Purple - parliamentary tier
          dim: "#374151",       // Muted gray - progress bar background
        },
      },
      fontFamily: {
        mono: ["JetBrains Mono", "monospace"],
        sans: ["Inter", "system-ui", "sans-serif"],
      },
    },
  },
  plugins: [],
};

export default config;
