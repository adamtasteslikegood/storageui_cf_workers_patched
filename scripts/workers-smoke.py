"""Test the production build on a loopback Worker with simulated bindings only."""

from __future__ import annotations

import base64
import http.client
import json
import os
import secrets
import socket
import subprocess
import sys
import time
import urllib.parse as url
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / ".cloudflare/output/v1"


def check(host: str, creds: dict[str, str]) -> None:
    origin = "http://" + host
    cookie = ""

    class Login(HTMLParser):
        def __init__(self):
            super().__init__()
            self.fields = {}

        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            if tag == "input" and attrs.get("name", "").startswith("$ACTION"):
                self.fields[attrs["name"]] = attrs.get("value", "")

    def req(m, path, body=None, hdr=None, desc=""):
        conn = http.client.HTTPConnection(host, timeout=15)
        headers = {"Origin": origin}
        if cookie:
            headers["Cookie"] = cookie
        conn.request(m, path, body, headers | (hdr or {}))
        r = conn.getresponse()
        data = r.read()
        print(desc or path.split("?")[0], r.status, len(data), flush=True)

        conn.close()
        return r, data

    r, _ = req("GET", "/", desc="Unauthenticated document browser")
    assert r.status in (302, 307) and r.getheader("Location", "").endswith("/login")
    assert req("POST", "/api/upload?key=unused-auth-check", b"")[0].status == 401
    r, html = req("GET", "/login")
    form = Login()
    form.feed(html.decode())
    assert len(form.fields) > 0
    form.fields.update(username=creds["AUTH_USERNAME"], password=creds["AUTH_PASSWORD"])
    b = "----StorageUiLocalTest" + secrets.token_hex(16)
    body = (
        "".join(
            "--"
            + b
            + '\r\nContent-Disposition: form-data; name="'
            + k
            + '"\r\n\r\n'
            + v
            + "\r\n"
            for k, v in form.fields.items()
        )
        + "--"
        + b
        + "--\r\n"
    )
    r, res = req(
        "POST",
        "/login",
        body.encode(),
        {
            "Content-Type": "multipart/form-data; boundary=" + b,
            "Referer": origin + "/login",
            "Accept": "text/html",
        },
        "Fixture login",
    )
    cookie = r.getheader("set-cookie", "").split(";")[0]
    assert "fs_session" in cookie, (r.status, len(res))
    r, html = req("GET", "/", desc="Authenticated document browser")
    assert r.status == 200
    assert all(creds[k].encode() not in html for k in ["AUTH_PASSWORD", "AUTH_SECRET"])
    manifest = Path(
        ".cloudflare/output/v1/workers/default/bundle/__vinext_action_owner_manifest.js"
    ).read_text()
    ids = {
        aid.split("#")[1]: aid
        for aid in json.loads(manifest.split("export default ")[1].strip().rstrip(";"))
    }
    refData = {"source": "env", "id": "worker-r2"}

    def action(name, *args):
        aid = ids[name + "Action"]
        r, data = req(
            "POST",
            "/",
            json.dumps(args).encode(),
            {
                "Next-Action": aid,
                "X-RSC-Action": aid,
                "Content-Type": "text/plain;charset=UTF-8",
                "Accept": "text/x-component",
                "RSC": "1",
                "Referer": origin + "/",
            },
            "Action " + name,
        )
        assert r.status == 200
        return data

    conns = action("listEnvConnections")
    assert b"worker-r2" in conns
    assert b'"accessKeyId":""' in conns and b'"secretAccessKey":""' in conns
    assert not any(creds[k].encode() in conns for k in ["AUTH_PASSWORD", "AUTH_SECRET"])

    key = "published/fixture-" + secrets.token_hex(12) + ".md"
    ref = base64.b64encode(b'{"source":"env","id":"worker-r2"}').decode()

    def put(k, data, mime):
        return req(
            "POST",
            "/api/upload?" + url.urlencode({"key": k}),
            data,
            {"x-storage-ref": ref, "Content-Type": mime},
            "Write " + mime,
        )[0]

    def get(k, hdr=None):
        return req(
            "GET",
            "/api/file?" + url.urlencode({"key": k, "c": "worker-r2"}),
            hdr=hdr,
            desc="Read object",
        )

    first = b"# Synthetic test\n\nVersion 1.\n"
    if creds["STORAGEUI_ALLOW_WRITE"] != "true":
        assert put(key, first, "text/markdown").status == 403
        assert b'"readOnly":true' in conns
        print("Read-only protection OK")
        return
    assert b'"readOnly":false' in conns
    assert put(key, first, "text/markdown").status == 200
    r, data = get(key)
    assert data == first and "no-store" in r.getheader("cache-control", "")
    next_data = first.replace(b"1.", b"2.")
    assert put(key, next_data, "text/markdown").status == 200
    assert get(key)[1] == next_data
    r, data = get(key, {"Range": "bytes=0-4"})
    assert r.status == 206 and data == next_data[:5]
    empty = key + ".empty.txt"
    assert put(empty, b"", "text/plain").status == 200 and get(empty)[1] == b""
    icon = Path("public/icon.png").read_bytes()
    image = key + ".png"
    assert put(image, icon, "image/png").status == 200
    assert get(image)[1] == icon
    thumb = "/api/thumbnail?" + url.urlencode(
        {"k": image, "c": "e_worker-r2", "w": 128}
    )
    r, data = req("GET", thumb, desc="Image transform")
    assert r.getheader("content-type") == "image/webp"
    assert r.status == 200 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    assert (
        req(
            "GET",
            thumb,
            hdr={"If-None-Match": r.getheader("etag")},
            desc="Unchanged thumbnail",
        )[0].status
        == 304
    )
    data = action("listFolder", refData, "published/", None)
    assert key.encode() in data

    def entry(k):
        return {"kind": "file", "key": k, "path": k}

    folder = "drafts-" + secrets.token_hex(12) + "/"
    renamed = key.rsplit(".", 1)[0] + "-edited.md"
    moved = folder + renamed.split("/")[-1]
    assert b'"ok":true' in action("createFolder", refData, folder)
    assert folder.encode() in action("listFolder", refData, "", None)
    assert b'"ok":true' in action(
        "renameEntry", refData, entry(key), renamed.split("/")[-1]
    )
    assert get(renamed)[1] == next_data
    assert b'"ok":true' in action("moveEntry", refData, entry(renamed), folder)
    assert get(moved)[1] == next_data
    listing = action("listFolder", refData, "published/", None)
    assert renamed.encode() not in listing
    assert b'"ok":true' in action("moveEntry", refData, entry(moved), "published/")
    assert get(renamed)[1] == next_data
    for k in [empty, image, renamed]:
        assert b'"ok":true' in action("deleteEntry", refData, entry(k))
    assert b'"ok":true' in action(
        "deleteEntry", refData, {"kind": "folder", "path": folder}
    )
    assert folder.encode() not in action("listFolder", refData, "", None)
    print("Folder and curation round-trip passed")


def preview(writable: bool) -> None:
    # A production preview loads .dev.vars.production before .dev.vars.
    # Use a new file for synthetic credentials, preserving all user settings.
    credentials = {
        "AUTH_USERNAME": "smoke",
        "AUTH_PASSWORD": secrets.token_hex(32),
        "AUTH_SECRET": secrets.token_hex(32),
        "STORAGEUI_ALLOW_WRITE": "true" if writable else "false",
    }
    variables = ROOT / ".dev.vars.production"
    with socket.socket() as port:
        port.bind(("127.0.0.1", 0))
        number = port.getsockname()[1]
    host = f"127.0.0.1:{number}"
    server = None
    fd = os.open(variables, os.O_CREAT | os.O_WRONLY | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "w") as f:
            for k, v in credentials.items():
                f.write(f"{k}={v}\n")
        server = subprocess.Popen(
            [
                "node",
                "node_modules/vite/bin/vite.js",
                "preview",
                "--host",
                "127.0.0.1",
                "--port",
                str(number),
                "--strictPort",
            ],
            stdout=subprocess.DEVNULL,
        )
        for _ in range(180):
            if server.poll() is not None:
                raise RuntimeError("Preview failed to start")
            try:
                with socket.create_connection(("127.0.0.1", number), timeout=1):
                    break
            except OSError:
                time.sleep(0.2)
        else:
            raise TimeoutError("Preview did not start")
        check(host, credentials)
    finally:
        if server is not None:
            server.terminate()
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()
        variables.unlink(missing_ok=True)


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run with Python assertions enabled.")
    os.chdir(ROOT)
    config = json.loads((BUILD / "workers/default/worker.config.json").read_text())
    mode = json.loads((BUILD / "config.json").read_text())["buildContext"]["mode"]
    if mode != "production" or any(
        config["env"][binding]["dev"].get("remote") is not False
        for binding in ("IMAGES", "DOCUMENTS")
    ):
        sys.exit("Use the local production build with both bindings simulated.")
    preview(False)
    preview(True)
    print("All local Workers checks passed")
