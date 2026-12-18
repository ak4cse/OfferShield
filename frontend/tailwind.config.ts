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
        paper: "#FAF8F0",
        "paper-alt": "#F3EFE4",
        ink: "#1C1917",
        "ink-muted": "#57534E",
        "ink-subtle": "#78716C",
        hairline: "#E4DFD1",
      },
      fontFamily: {
        serif: ["var(--font-serif)", "Georgia", "serif"],
        sans: ["var(--font-sans)", "system-ui", "sans-serif"],
        mono: ["var(--font-mono)", "monospace"],
      },
      boxShadow: {
        paper: "0 1px 3px rgba(28, 25, 23, 0.04), 0 8px 24px rgba(28, 25, 23, 0.04)",
        "paper-lg": "0 4px 12px rgba(28, 25, 23, 0.05), 0 16px 40px rgba(28, 25, 23, 0.06)",
      },
    },
  },
  plugins: [],
};

export default config;
