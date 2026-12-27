# Storage UI on Cloudflare Workers

This local prototype adapts [Storage UI](https://github.com/hahahumble/storageui/tree/bc9ceef8a37f2959a2c35928a36aa78fb8ce898d) at `bc9ceef` to Cloudflare Workers. It keeps the original interface. The preview uses simulated R2 storage and image transformations. No Cloudflare account or container is needed to try it.

## Local preview

From the extracted `storageui-workers` directory, use a recent Node.js and Bun. The tested versions were Node.js 26.15.1 and Bun 1.4.4.

```sh
bun install --frozen-lockfile --ignore-scripts
node scripts/worker-local.mjs
bun run build:vinext
bun run start:vinext --host 127.0.0.1 --port 42972 --strictPort
```

Open [the preview](http://127.0.0.1:42972/). Use the username and password in the local `.dev.vars` file. The setup script creates a random local password and a separate session secret. It leaves an existing file alone. Keep that file private. This preview allows writes to the local simulator. Change `STORAGEUI_ALLOW_WRITE` to `false` and restart the preview to test read-only access.

Select **Documents** in the sidebar. Create `drafts` and `published`, upload a Markdown file into drafts, edit it, then move it to published. An image can be used to try thumbnails. The simulator keeps data under `.cloudflare/state`. Use disposable test material. The original app can also make real external connections if you manually configure them.

## Check the build

Run these after building. The Python test uses the standard library and starts its own loopback previews with temporary credentials. It requires local R2 and Images bindings and will stop if `.dev.vars.production` already exists.

```sh
bun run typecheck
bun run lint
python3 scripts/workers-smoke.py
```

The tests exercise the production Worker over HTTP. They cover sign-in, unauthorized requests, read-only enforcement, listing the bound bucket, uploads, text replacement, range reads, empty files, WebP thumbnails, thumbnail validation, folder creation, rename, moves and deletion of the test fixtures. They use Storage UI's server actions for the sidebar and file operations. These checks do not exercise every browser control or Office viewer.

## What changed

- The Vite build uses [vinext](https://developers.cloudflare.com/workers/framework-guides/web-apps/nextjs/) and Cloudflare's Vite plugin. The upstream Next.js commands remain available. The Workers build was the target of this test.
- The Documents connection uses a native R2 binding via Files SDK. File reads and uploads use authenticated same-origin routes. No S3 access keys, public bucket, or browser-to-R2 CORS configuration are required for this binding.
- The Worker streams R2 images to the [Images binding](https://developers.cloudflare.com/images/optimization/binding/). The Node.js path retains Sharp.
- The changes remove a React type alias that conflicted with runtime resolution and adjust DOM typings in three download handlers. The Vite build pins matching React 19.3.1 packages. ESLint 9 is pinned for compatibility with the upstream React plugin.
- The original Apache 2.0 license is in LICENSE.md. This package includes the local changes dated December 27, 2026. The accompanying patch identifies the modified files.

## Before using a live account

This is a local feasibility build. It does not create resources, configure Access or connect to AI Search.

1. Select a dedicated private bucket. The proposed name is `storageui-content`. The binding is named `DOCUMENTS`. Match the name in `cloudflare.config.ts` and the display name in `lib/storage/connections-server.ts` to the intended bucket. Keep the local bindings simulated.
2. Protect the entire Worker, including previews, with [Cloudflare Access](https://developers.cloudflare.com/workers/configuration/cloudflare-access/). Configure unique secrets for `AUTH_USERNAME`, `AUTH_PASSWORD` and `AUTH_SECRET`. Start with `STORAGEUI_ALLOW_WRITE=false`. The app hides the bound bucket if its login credentials are absent. Use a separate source for production credentials.
3. Confirm Images availability, transformation pricing and real upload sizes before accepting production traffic. The Worker proxies uploads, so the account's request size limits apply. The original Storage UI provider integrations use their own access methods.
4. Connect a dedicated AI Search instance in the `default` namespace to that R2 bucket. Keep public endpoints off. Include only `published/**` with [R2 path filtering](https://developers.cloudflare.com/ai-search/configuration/data-source/r2/). Keep public Artazzen search separate. Objects outside the prefix still belong to the bucket and are available to its authorized users.
5. Confirm the first [sync job](https://developers.cloudflare.com/ai-search/configuration/indexing/syncing/) finishes. Test add, edit and removal with a disposable document. Index updates are asynchronous. An object moved out of the prefix can still appear in results until a successful sync. Use access controls for immediate revocation.

The file manager changes source objects. The prototype does not add AI Search status indicators, model routing, collaboration history, or version recovery.
