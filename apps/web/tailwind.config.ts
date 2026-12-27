import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./lib/**/*.{js,ts,jsx,tsx,mdx}",
  ],

  theme: {
    extend: {
      // -----------------------------------------------------------------------
      // Typography
      // -----------------------------------------------------------------------
      fontFamily: {
        sans: ["var(--font-inter)", "system-ui", "sans-serif"],
      },

      // -----------------------------------------------------------------------
      // Color Palette — Design System Tokens
      // -----------------------------------------------------------------------
      colors: {
        // Brand: sea green — primary UI chrome, CTAs, focus rings
        brand: {
          50:  "#effdf9",
          100: "#cdf6ed",
          200: "#a4ecdd",
          300: "#78dece",
          400: "#58cebb",
          500: "#23ad9b",
          600: "#0c786e",
          700: "#09625b",
          800: "#124e4c",
          900: "#133e40",
          950: "#072d31",
        },
        // Accent: warm amber — highlights, streamed content badges, CTAs
        accent: {
          300: "#fcd34d",
          400: "#fbbf24",
          500: "#f59e0b",
          600: "#d97706",
        },
        // Surface: slate-blue darks — page, card, input backgrounds
        surface: {
          50:  "#f8fafc",
          100: "#f1f5f9",
          200: "#e2e8f0",
          700: "#2e5058",   // added: hover states, active items
          800: "#1b3943",
          900: "#102933",
          950: "#081b24",
        },
        // Success: emerald green — saved, confirmed, healthy states
        success: {
          300: "#6ee7b7",
          400: "#34d399",
          500: "#10b981",
          600: "#059669",
          900: "#064e3b",
        },
        // Warning: amber — caution, budget near-limit
        warning: {
          300: "#fcd34d",
          400: "#fbbf24",
          500: "#f59e0b",
          600: "#d97706",
          900: "#78350f",
        },
        // Danger: rose — errors, destructive actions
        danger: {
          300: "#fca5a5",
          400: "#f87171",
          500: "#ef4444",
          600: "#dc2626",
          900: "#7f1d1d",
        },
      },

      // -----------------------------------------------------------------------
      // Spacing — Shell-specific tokens
      // -----------------------------------------------------------------------
      spacing: {
        "sidebar":        "240px",
        "sidebar-rail":   "64px",
        "topnav":         "56px",
        "bottomnav":      "60px",
      },

      // -----------------------------------------------------------------------
      // Animation
      // -----------------------------------------------------------------------
      keyframes: {
        // Existing
        "fade-in": {
          "0%":   { opacity: "0", transform: "translateY(8px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        "pulse-slow": {
          "0%, 100%": { opacity: "1" },
          "50%":      { opacity: "0.5" },
        },
        // New — skeleton shimmer
        "shimmer": {
          "0%":   { backgroundPosition: "-200% 0" },
          "100%": { backgroundPosition: "200% 0" },
        },
        // New — sidebar slide
        "slide-in-left": {
          "0%":   { transform: "translateX(-100%)" },
          "100%": { transform: "translateX(0)" },
        },
        "slide-out-left": {
          "0%":   { transform: "translateX(0)" },
          "100%": { transform: "translateX(-100%)" },
        },
        // New — toast notifications
        "toast-in": {
          "0%":   { opacity: "0", transform: "translateY(16px) scale(0.95)" },
          "100%": { opacity: "1", transform: "translateY(0) scale(1)" },
        },
        "toast-out": {
          "0%":   { opacity: "1", transform: "translateY(0) scale(1)" },
          "100%": { opacity: "0", transform: "translateY(8px) scale(0.95)" },
        },
        // New — switch thumb
        "switch-on": {
          "0%":   { transform: "translateX(0)" },
          "100%": { transform: "translateX(20px)" },
        },
        // Phase 9M — card/page entrance
        "slide-up": {
          "0%":   { opacity: "0", transform: "translateY(10px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        "scale-in": {
          "0%":   { opacity: "0", transform: "scale(0.96)" },
          "100%": { opacity: "1", transform: "scale(1)" },
        },
      },
      animation: {
        "fade-in":       "fade-in 0.3s ease-out",
        "slide-up":      "slide-up 0.3s ease-out",
        "scale-in":      "scale-in 0.2s ease-out",
        "pulse-slow":    "pulse-slow 2s cubic-bezier(0.4, 0, 0.6, 1) infinite",
        "shimmer":       "shimmer 1.8s linear infinite",
        "slide-in-left": "slide-in-left 0.25s ease-out",
        "slide-out-left":"slide-out-left 0.2s ease-in",
        "toast-in":      "toast-in 0.2s ease-out",
        "toast-out":     "toast-out 0.15s ease-in forwards",
      },

      // -----------------------------------------------------------------------
      // Border radius
      // -----------------------------------------------------------------------
      borderRadius: {
        "xl":  "0.75rem",
        "2xl": "1rem",
        "3xl": "1.5rem",
      },

      // -----------------------------------------------------------------------
      // Box shadow — elevation scale
      // -----------------------------------------------------------------------
      boxShadow: {
        "elevation-1": "0 1px 3px 0 rgb(0 0 0 / 0.4), 0 1px 2px -1px rgb(0 0 0 / 0.4)",
        "elevation-2": "0 4px 6px -1px rgb(0 0 0 / 0.5), 0 2px 4px -2px rgb(0 0 0 / 0.5)",
        "elevation-3": "0 10px 15px -3px rgb(0 0 0 / 0.5), 0 4px 6px -4px rgb(0 0 0 / 0.5)",
        "brand-glow":  "0 0 20px rgb(99 102 241 / 0.3)",
        "brand-glow-lg":"0 0 40px rgb(99 102 241 / 0.2)",
      },
    },
  },

  plugins: [],
};

export default config;
