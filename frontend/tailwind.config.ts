import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          900: "#0d1b2a",
          800: "#1a2035",
          700: "#1a3a5c",
          600: "#1a5276",
          500: "#2471a3",
          400: "#2980b9",
          300: "#5dade2",
          100: "#d6eaf8",
          50:  "#eaf4fd",
        },
      },
    },
  },
  plugins: [],
};

export default config;
