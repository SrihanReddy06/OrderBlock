import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: ["class"],
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        background: "var(--background)",
        foreground: "var(--foreground)",
        border: "var(--border)",
        terminal: {
          bg: "#0B0E14",
          card: "#121721",
          border: "#1E2638",
          subtle: "#182030",
          text: "#E2E8F0",
          muted: "#94A3B8",
          green: "#00C076",
          red: "#FF3B53",
          yellow: "#FBBF24",
          blue: "#38BDF8",
          purple: "#A855F7"
        }
      },
      fontFamily: {
        mono: ["JetBrains Mono", "SFMono-Regular", "Menlo", "Monaco", "Consolas", "monospace"],
        sans: ["Inter", "-apple-system", "BlinkMacSystemFont", "Segoe UI", "sans-serif"]
      }
    },
  },
  plugins: [],
};
export default config;
