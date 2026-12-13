#!/usr/bin/env python3
"""Tiny CDP client for a signed-in Chrome showing Google AI Studio (remote-debugging port $CDP_PORT, default 9333).

python3 cdp.py eval '<js expression>'     -> prints JSON result
python3 cdp.py shot out.png               -> screenshot

Needs the `websockets` package (imported only when a session is opened).
"""
import asyncio, json, os, sys, base64, urllib.request

PORT = int(os.environ.get("CDP_PORT", "9333"))


def page_ws(match="aistudio.google.com"):
    tabs = json.load(urllib.request.urlopen(f"http://localhost:{PORT}/json"))
    for t in tabs:
        if t["type"] == "page" and match in t["url"]:
            return t["webSocketDebuggerUrl"]
    raise SystemExit("no aistudio tab")


class CDP:
    def __init__(self, ws): self.ws, self.i = ws, 0
    async def call(self, method, **params):
        self.i += 1; mid = self.i
        await self.ws.send(json.dumps({"id": mid, "method": method, "params": params}))
        while True:
            m = json.loads(await self.ws.recv())
            if m.get("id") == mid:
                if "error" in m: raise RuntimeError(m["error"])
                return m["result"]
    async def eval(self, expr, await_promise=True):
        r = await self.call("Runtime.evaluate", expression=expr, returnByValue=True, awaitPromise=await_promise)
        if "exceptionDetails" in r: raise RuntimeError(json.dumps(r["exceptionDetails"])[:500])
        return r["result"].get("value")


async def session(fn, match="aistudio.google.com"):
    import websockets
    async with websockets.connect(page_ws(match), max_size=200_000_000) as ws:
        return await fn(CDP(ws))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "eval":
        print(json.dumps(asyncio.run(session(lambda c: c.eval(sys.argv[2]))), ensure_ascii=False, indent=1))
    elif cmd == "shot":
        async def f(c):
            r = await c.call("Page.captureScreenshot", format="png")
            open(sys.argv[2], "wb").write(base64.b64decode(r["data"]))
        asyncio.run(session(f)); print(sys.argv[2])
