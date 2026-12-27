import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Relative asset URLs are required because Electron loads the built app via file://.
export default defineConfig({
  plugins: [react()],
  base: "./",
});
