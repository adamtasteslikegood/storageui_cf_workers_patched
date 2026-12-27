import "server-only"

import type { R2Bucket } from "files-sdk/r2"
import sharp from "sharp"

// The original Next.js server. Vite selects platform.workers.ts on Workers.
export function boundBucket(): R2Bucket | undefined {
  return undefined
}

sharp.cache(false)
sharp.concurrency(1)

export async function resizeThumbnail(
  source: Buffer | ReadableStream<Uint8Array>,
  width: number,
  quality: number
) {
  const bytes = Buffer.isBuffer(source)
    ? source
    : Buffer.from(await new Response(source).arrayBuffer())
  return sharp(bytes, { failOn: "none", limitInputPixels: 100_000_000 })
    .rotate()
    .resize(width, width, { fit: "outside", withoutEnlargement: true })
    .webp({ quality })
    .toBuffer()
}
