![storage ui cover](public/readme/github-banner.png)

# Storage UI for Cloudflare Workers

**[Workers setup and changes](CF_Workers_PATCH/README.md)** · [Download the source ZIP](https://github.com/adamtasteslikegood/storageui_cf_workers_patched/raw/refs/heads/main/CF_Workers_PATCH/storageui-workers.zip) · [View the patch](https://github.com/adamtasteslikegood/storageui_cf_workers_patched/blob/main/CF_Workers_PATCH/storageui-workers.patch)

This repository contains [Storage UI](https://github.com/hahahumble/storageui/tree/bc9ceef8a37f2959a2c35928a36aa78fb8ce898d) with a Cloudflare Workers build. Browse and edit files in a private R2 bucket using the **Documents** connection. The Worker handles file transfers through a native binding and streams thumbnails through Cloudflare Images.

**Already cloned this repository?** The patch is applied. [Run the local preview](CF_Workers_PATCH/README.md#run-locally) with simulated storage, without a Cloudflare account, S3 keys or Docker. The [patch guide](CF_Workers_PATCH/README.md#what-changed) maps each change to its source files.

## Upstream Storage UI

<p align="start">
  <a href="https://storageui.dev">Website</a> ·
  <a href="https://demo.storageui.dev">Demo</a> ·
  <a href="https://storageui.dev/docs">Documentation</a>
</p>

<p align="start">
  <a href="./README.md"><img alt="README in English" src="https://img.shields.io/badge/English-d9d9d9"></a>
  <a href="./docs/zh-CN/README.md"><img alt="简体中文文件" src="https://img.shields.io/badge/简体中文-d9d9d9"></a>
</p>

Open-source file browser for S3, R2, and other storage backends. Browse, preview, search, and manage files in a modern, self-hosted web interface.

## Features

- Icon, list, column, and gallery views
- Search, filtering, sorting, and lazy folder loading
- PDF, DOCX, XLSX, image, text, and code previews
- Multiple storage connections with local persistence
- Per-bucket read-only mode for environment-configured connections
- Responsive layout and dark mode

## Upstream quick start

The Docker image and Vercel button below use the original upstream project. For the Workers build, follow the [Workers guide](CF_Workers_PATCH/README.md).

### Docker

A prebuilt image is published on Docker Hub. Pull it, then run with your environment variables:

```bash
docker pull hahahumble/storageui

docker run -d \
  --name storage-ui \
  --restart unless-stopped \
  -p 3000:3000 \
  --env-file .env \
  hahahumble/storageui
```

Create a `.env` file with the `STORAGE_1_*` variables (see [`.env.example`](.env.example)) before running.

### Deploy with Vercel

[![Deploy with Vercel](https://vercel.com/button)](https://vercel.com/new/clone?repository-url=https://github.com/hahahumble/storageui)

### Local development

```bash
bun install
cp .env.example .env.local
bun run dev
```

Open `http://localhost:3000`. You can add a storage connection from the UI, or preconfigure server-side buckets by filling the `STORAGE_1_*` variables in `.env.local`.

## License

[Apache-2.0](LICENSE.md)
