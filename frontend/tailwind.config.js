/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        // Bloomberg Terminal color palette
        bb: {
          bg: "#0a0a0a",
          panel: "#111111",
          border: "#2a2a2a",
          orange: "#ff8c00",
          amber: "#ffb347",
          green: "#00c853",
          red: "#ff1744",
          blue: "#448aff",
          cyan: "#00e5ff",
          white: "#e0e0e0",
          muted: "#666666",
          yellow: "#ffd600",
        },
      },
      fontFamily: {
        mono: ['"JetBrains Mono"', '"Fira Code"', "Consolas", "monospace"],
        terminal: ['"IBM Plex Mono"', '"Courier New"', "monospace"],
      },
    },
  },
  plugins: [],
};
