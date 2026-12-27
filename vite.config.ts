import { fileURLToPath } from "node:url"
import { cloudflare } from "@cloudflare/vite-plugin"
import vinext from "vinext"
import { defineConfig } from "vite"

export default defineConfig({
  resolve: {
    alias: {
      "@/lib/storage/platform": fileURLToPath(
        new URL("./lib/storage/platform.workers.ts", import.meta.url)
      ),
    },
  },
  plugins: [
    vinext(),
    cloudflare({
      viteEnvironment: {
        name: "rsc",
        childEnvironments: ["ssr"],
      },
    }),
  ],
})
