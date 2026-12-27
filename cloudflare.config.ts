import { bindings, defineConfig, defineWorker } from "cf/config"

export default defineConfig({
  worker: defineWorker({
    name: "storageui-worker",
    entrypoint: "vinext/server/fetch-handler",
    compatibilityDate: "2026-12-27",
    assets: {
      htmlHandling: "none",
      notFoundHandling: "none",
      runWorkerFirst: ["/*", "!/_next/static/*", "!/*/_next/static/*"],
    },
    env: {
      ASSETS: bindings.assets(),
      AUTH_USERNAME: bindings.secret(),
      AUTH_PASSWORD: bindings.secret(),
      AUTH_SECRET: bindings.secret(),
      STORAGEUI_ALLOW_WRITE: bindings.secret(),
      DOCUMENTS: bindings.r2({
        name: "storageui-content",
        dev: { remote: false },
      }),
      IMAGES: bindings.images({ dev: { remote: false } }),
    },
  }),
})
