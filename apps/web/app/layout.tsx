import type { Metadata, Viewport } from "next";
import "./globals.css";
import { Providers } from "@/components/providers";


// ---------------------------------------------------------------------------
// Metadata — applied to all pages unless overridden at the page level.
// ---------------------------------------------------------------------------
export const metadata: Metadata = {
  title: {
    default: "VoyageAI — AI-Powered Travel Planning",
    template: "%s | VoyageAI",
  },
  description:
    "Plan your perfect Indian journey with AI-powered recommendations. Get personalised itineraries, smart budget breakdowns, and curated experiences — in seconds.",
  keywords: ["travel planning", "AI itinerary", "India travel", "trip planner"],
  authors: [{ name: "VoyageAI" }],
  openGraph: {
    type: "website",
    locale: "en_IN",
    title: "VoyageAI — AI-Powered Travel Planning",
    description: "Plan your perfect journey with AI.",
    siteName: "VoyageAI",
  },
};

export const viewport: Viewport = {
  themeColor: "#0f172a",
  width: "device-width",
  initialScale: 1,
};

// ---------------------------------------------------------------------------
// Root Layout
// ---------------------------------------------------------------------------
export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
