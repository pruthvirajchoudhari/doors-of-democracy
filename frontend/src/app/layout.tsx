/**
 * Root Layout - Applies global styling and metadata to all pages.
 *
 * This is a Next.js App Router layout component. It wraps every page with:
 * - Dark theme (class="dark" on <html>)
 * - Global CSS (Tailwind + custom component classes)
 * - SEO metadata (title, description)
 * - Base body styling (black background, white text, antialiased fonts)
 *
 * The dark theme is intentional - civic tech should feel serious and data-driven,
 * not cheerful and cartoonish. The high contrast makes data readable.
 */

import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Doors of Democracy - Your Ward. Your Leader. Your Mandate.",
  description:
    "Hyper-local civic dashboard routing citizens to their exact political representatives across 3 tiers of Indian governance.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <body className="bg-civic-black text-civic-white min-h-screen antialiased">
        {children}
      </body>
    </html>
  );
}
