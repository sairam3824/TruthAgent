import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./lib/**/*.{ts,tsx}"
  ],
  theme: {
    extend: {
      colors: {
        ink: "#0f1727",
        mist: "#f4efe6",
        signal: "#ff6b3d",
        proof: "#166a59",
        panel: "#fff9ef",
        line: "#d7cfbf"
      },
      fontFamily: {
        sans: ["var(--font-sans)"],
        display: ["var(--font-display)"]
      },
      boxShadow: {
        card: "0 22px 50px rgba(21, 35, 58, 0.12)"
      },
      backgroundImage: {
        grain:
          "radial-gradient(circle at 10% 10%, rgba(255,107,61,0.16), transparent 30%), radial-gradient(circle at 85% 15%, rgba(22,106,89,0.16), transparent 25%), linear-gradient(135deg, rgba(255,249,239,0.95), rgba(242,234,220,0.96))"
      }
    }
  },
  plugins: []
};

export default config;
