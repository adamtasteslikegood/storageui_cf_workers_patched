import "server-only"

import { env } from "cloudflare:workers"
import type { R2Bucket } from "files-sdk/r2"

import { isAuthEnabled } from "@/lib/auth/core"

// Leave the private bucket unavailable if the operator has not configured login.
export function boundBucket(): R2Bucket | undefined {
  return isAuthEnabled() ? (env.DOCUMENTS as unknown as R2Bucket) : undefined
}

export async function resizeThumbnail(
  source: Buffer | ReadableStream<Uint8Array>,
  width: number,
  quality: number
) {
  const input = Buffer.isBuffer(source)
    ? new Response(new Uint8Array(source)).body
    : source
  if (!input) throw new Error("Missing image data")
  const result = await env.IMAGES.input(input)
    .transform({ width, height: width, fit: "cover" })
    .output({ format: "image/webp", quality })
  const response = result.response()
  if (!response.ok) throw new Error("Could not render thumbnail")
  return new Uint8Array(await response.arrayBuffer())
}
