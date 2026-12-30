# Storage UI on Cloudflare Workers

Run the Storage UI file manager with a private R2 bucket and Cloudflare Images. The local preview simulates both services. You can try the file manager without a Cloudflare account, S3 keys or a container.

**[Download the ZIP](https://github.com/adamtasteslikegood/storageui_cf_workers_patched/raw/refs/heads/main/CF_Workers_PATCH/storageui-workers.zip)** · **[Download the patch](https://github.com/adamtasteslikegood/storageui_cf_workers_patched/raw/refs/heads/main/CF_Workers_PATCH/storageui-workers.patch)** · [Read the diff](https://github.com/adamtasteslikegood/storageui_cf_workers_patched/blob/main/CF_Workers_PATCH/storageui-workers.patch) · [Upstream source](https://github.com/hahahumble/storageui/tree/bc9ceef8a37f2959a2c35928a36aa78fb8ce898d)

## Choose one starting point

| Starting point | What to do |
| --- | --- |
| This repository | The changes are already applied. From the repository root, [run locally](#run-locally). |
| `storageui-workers.zip` | Extract it, enter `storageui-workers/` and [run locally](#run-locally). |
| Upstream Storage UI | Use the patch with the exact upstream commit below. |

The ZIP and the patched upstream checkout contain the same source, including this guide. Both omit the generated ZIP and patch to avoid embedding the downloads in themselves.

### Apply the patch to upstream

Start in the directory containing the downloaded `storageui-workers.patch`. These commands create a fresh checkout of [hahahumble/storageui at `bc9ceef`](https://github.com/hahahumble/storageui/commit/bc9ceef8a37f2959a2c35928a36aa78fb8ce898d). Use an empty destination so your existing work stays intact.

```sh
git init storageui-upstream
cd storageui-upstream
git fetch --depth=1 https://github.com/hahahumble/storageui.git bc9ceef8a37f2959a2c35928a36aa78fb8ce898d
git switch -c workers FETCH_HEAD
git apply --check --index ../storageui-workers.patch
git apply --index ../storageui-workers.patch
git diff --cached --stat
```

The check succeeds silently. If it fails, verify the commit with `git rev-parse HEAD` and check for local edits with `git status --short`. The second `git apply` stages the changes for review. Use `git diff --cached -- . ':(exclude)bun.lock'` to read the implementation without the dependency lockfile.

## Run locally

Use Node.js and Bun. The tested versions are Node.js 26.15.1 and Bun 1.4.4. Run these commands from the directory containing `package.json`. Installing dependencies requires network access.

```sh
bun install --frozen-lockfile --ignore-scripts
node scripts/worker-local.mjs
bun run build:vinext
bun run start:vinext --host 127.0.0.1 --port 42972 --strictPort
```

1. Open [the local preview](http://127.0.0.1:42972/). If the port is busy, choose another port in the command and URL.
2. Sign in with `AUTH_USERNAME` and `AUTH_PASSWORD` from the local `.dev.vars` file. Setup creates a random password and session secret on the first run. It preserves an existing file. Keep the file private.
3. Select **Documents**, create a folder and upload a disposable Markdown file. Edit and save it, then download it to verify your changes. Try a PNG to check thumbnail generation.

The local setup enables writes to the simulator. Set `STORAGEUI_ALLOW_WRITE=false` in `.dev.vars` and restart the preview to try read-only mode. The simulator stores files under `.cloudflare/state/`. Any external storage connections you add yourself can access real data.

## What changed

| Area | Changes from upstream |
| --- | --- |
| Build | [Vite configuration](../vite.config.ts) selects [vinext](https://developers.cloudflare.com/workers/framework-guides/web-apps/nextjs/) and the Cloudflare Vite plugin. [Worker configuration](../cloudflare.config.ts) declares static assets, R2, Images and secrets. The original Next.js commands remain available. |
| Analytics | The [app layout](../app/layout.tsx) loads Vercel Analytics only when `VERCEL=1`. On Workers the analytics script URL would redirect to the login page and return HTML. |
| Private R2 | [Connection setup](../lib/storage/connections-server.ts) registers **Documents** through Files SDK when login is configured. The [file browser](../lib/storage/hooks/use-file-system.ts) uses same-origin [reads](../app/api/file/route.ts) and [uploads](../app/api/upload/route.ts) for that binding. The browser needs no R2 credentials. |
| Thumbnails | The [Workers adapter](../lib/storage/platform.workers.ts) streams bound objects into the [Images binding](https://developers.cloudflare.com/images/optimization/binding/). The [Node adapter](../lib/storage/platform.ts) retains Sharp. [Thumbnail handling](../lib/storage/thumbnails-server.ts) keeps Worker streams within a single request. |
| Compatibility | [Dependencies](../package.json) pin matching React packages and ESLint 9. [TypeScript configuration](../tsconfig.json) removes a React alias and includes Worker types. The DOCX, PDF and XLSX download handlers use `appendChild` for DOM type compatibility. |
| Local tools | [Credential setup](../scripts/worker-local.mjs) and [smoke tests](../scripts/workers-smoke.py) exercise the local build. Git and Docker exclusions keep local credentials and simulated storage out of the distribution. |

### Verify the build

After building, run the following from the project root. The smoke tests use Python 3.9 or newer and its standard library.

```sh
bun run typecheck
bun run lint
python3 scripts/workers-smoke.py
```

The test starts its own loopback previews, checks sign-in and read-only enforcement, then exercises file listing, text replacement, partial reads, empty files, thumbnails, folder creation, rename, move and deletion of test fixtures. It requires simulated bindings and stops if `.dev.vars.production` already exists. A successful run ends with `All local Workers checks passed`.

These checks cover local HTTP routes and server actions. They do not verify a live deployment or browser interactions. During the build, vinext warns that it ignores some upstream webpack settings. If spreadsheet previews matter for your use case, open a sample XLSX in the local preview to check the WebAssembly viewer.

## Before using live storage

- Set the private bucket name for `DOCUMENTS` in [cloudflare.config.ts](../cloudflare.config.ts) and match the displayed bucket name in [connections-server.ts](../lib/storage/connections-server.ts). The example uses `storageui-content`. Keep `dev.remote` set to `false` for local tests.
- Protect production and preview URLs with [Cloudflare Access](https://developers.cloudflare.com/workers/configuration/cloudflare-access/). Configure fresh `AUTH_USERNAME`, `AUTH_PASSWORD` and `AUTH_SECRET` values as Worker secrets. Start with `STORAGEUI_ALLOW_WRITE=false`. Check access before enabling writes. The binding stays hidden without login credentials.
- Check Images availability and pricing, then test your expected upload sizes against the account's request limits. The Worker proxies transfers for the native binding.
- Optional indexing with [AI Search](https://developers.cloudflare.com/ai-search/configuration/data-source/r2/) is a separate setup. For example, include only `published/**` to keep drafts out of an index. [Sync jobs](https://developers.cloudflare.com/ai-search/configuration/indexing/syncing/) are asynchronous. Use authorization to restrict access immediately.

### Uploads and previews

The **50 MiB** setting limits the [Excel preview](../components/viewers/xlsx/xlsx-viewer.tsx). A larger workbook can still be stored and downloaded if it fits the upload limit.

For **Documents**, the [browser](../lib/storage/hooks/use-file-system.ts) sends one request per file to [`/api/upload`](../app/api/upload/route.ts). The Worker streams the body to R2. The [Cloudflare request body limit](https://developers.cloudflare.com/workers/platform/limits/#request-and-response-limits) applies before R2 receives it. On a custom domain, the zone plan sets the ceiling (100 MB on Free and Pro, 200 MB on Business). Check the effective limit for your hostname. An oversized request can return HTTP 413.

For a large folder, drag the folder into Documents to transfer its files individually and preserve their paths. Empty folders are skipped. For a single large archive, use an [R2 multipart uploader](https://developers.cloudflare.com/r2/objects/upload-objects/#multipart-upload) such as an S3-compatible client configured for the private bucket. This build does not split Documents uploads into parts.

### Redeploy an existing Worker

Confirm the account with `node_modules/.bin/cf auth whoami`. Check that the bucket exists and that the [Worker-level Access policy](https://developers.cloudflare.com/workers/configuration/cloudflare-access/#protect-one-worker) covers production and previews. Set `STORAGEUI_URL` to the Worker's HTTPS origin, without a trailing slash.

Keep the four Worker secrets in a private JSON file outside the checkout, readable only by your user. Use string values for all four keys, including `"false"` or `"true"` for `STORAGEUI_ALLOW_WRITE`. Keep local preview credentials separate.

```sh
secrets="$HOME/.config/storageui/storageui-worker.json"
NEXT_PUBLIC_APP_URL="${STORAGEUI_URL:?Set the Worker origin}" bun run build:vinext &&
  python3 scripts/workers-smoke.py &&
  node_modules/.bin/cf deploy --prebuilt --no-provision --secrets-file "$secrets" --dry-run
```

Check the Worker name in `cloudflare.config.ts` and the `DOCUMENTS` bucket in the dry run. To publish that same build, run the following command.

```sh
node_modules/.bin/cf deploy --prebuilt --no-provision --secrets-file "$secrets"
```

Open the production and preview URLs in a private browser window. Both should require Cloudflare Access before the Storage UI login. After signing in, select **Documents** and confirm the expected write mode.

## Rebuild the downloads

The [packaging script](../scripts/package-workers.sh) compares the Git index with the pinned upstream revision. It uses Git with `git archive --mtime` support. Review and stage your intended source changes first. Fetch the upstream commit once per clone if needed.

```sh
git fetch --no-tags --depth=1 https://github.com/hahahumble/storageui.git bc9ceef8a37f2959a2c35928a36aa78fb8ce898d
sh scripts/package-workers.sh
git add CF_Workers_PATCH/storageui-workers.patch CF_Workers_PATCH/storageui-workers.zip
```

The script rebuilds both files from the same snapshot. The [Apache 2.0 license](../LICENSE.md) is included in the source.
