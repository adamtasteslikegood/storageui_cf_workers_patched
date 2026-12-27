// Set up credentials for the local emulator only. Never replace an existing file.
import { randomBytes } from "node:crypto"
import { writeFileSync } from "node:fs"

const secret = () => randomBytes(32).toString("hex")
const vars = [
  "AUTH_USERNAME=preview",
  `AUTH_PASSWORD=${secret()}`,
  `AUTH_SECRET=${secret()}`,
  "STORAGEUI_ALLOW_WRITE=true",
  "",
].join("\n")

try {
  writeFileSync(".dev.vars", vars, { flag: "wx", mode: 0o600 })
  console.log(
    "Created .dev.vars. Use the local preview username and password in that file."
  )
} catch (error) {
  if (error.code !== "EEXIST") throw error
  console.log("Keeping your existing .dev.vars file.")
}
