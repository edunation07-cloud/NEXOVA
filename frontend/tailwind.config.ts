import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        canvas: "#080B14",
        surface: "#0E1321",
        elevated: "#131A2B",
        border: "#202A40",
        muted: "#8A96AE",
        accent: "#8B7CFF",
        electric: "#5B9DFF",
      },
      fontFamily: {
        sans: ["Arial", "Helvetica", "sans-serif"],
      },
      boxShadow: {
        glow: "0 0 50px rgba(91, 87, 220, 0.12)",
      },
    },
  },
  plugins: [],
};

export default config;
