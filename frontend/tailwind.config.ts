import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        surface: "#f7f7f4",
        ink: "#202124",
        muted: "#646a73",
        line: "#d9ddd7",
        accent: "#166a5c"
      }
    }
  },
  plugins: []
};

export default config;
