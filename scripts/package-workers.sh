#!/bin/sh
# Rebuild the two distribution files from a single reviewed Git index.
set -eu

cd "$(git rev-parse --show-toplevel)"
base=bc9ceef8a37f2959a2c35928a36aa78fb8ce898d
bundle=CF_Workers_PATCH/storageui-workers
if ! git cat-file -e "$base^{commit}" 2>/dev/null; then
  echo "Fetch the upstream revision first with this command." >&2
  echo "git fetch --no-tags --depth=1 https://github.com/hahahumble/storageui.git $base" >&2
  exit 1
fi

snapshot=$(git write-tree)
git cat-file -e "$snapshot:CF_Workers_PATCH/README.md"
tmp=$(mktemp -d "${TMPDIR:-/tmp}/storageui-package.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 1' HUP INT TERM

# Exclude the downloads themselves from both representations.
set -- . ":(exclude)$bundle.patch" ":(exclude)$bundle.zip"
# Leave empty context lines blank so the checked-in patch passes Git's whitespace check.
git -c diff.suppressBlankEmpty=true diff --binary --full-index --no-ext-diff --no-textconv --no-color \
  --src-prefix=a/ --dst-prefix=b/ "$base" "$snapshot" -- "$@" > "$tmp/source.patch"

# A fixed timestamp keeps identical source snapshots reproducible.
TZ=UTC git archive --format=zip --prefix=storageui-workers/ \
  --mtime=2026-12-27T00:00:00Z -o "$tmp/source.zip" "$snapshot" -- "$@"
mv "$tmp/source.patch" "$bundle.patch"
mv "$tmp/source.zip" "$bundle.zip"
git apply --stat "$bundle.patch"
