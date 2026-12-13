#!/usr/bin/env python3
"""Browser fallback: generate speech in the FREE Google AI Studio speech playground by driving a real,
signed-in Chrome over CDP (remote-debugging port $CDP_PORT, default 9333 - see cdp.py).

Start the browser once, sign in by hand (Google refuses sign-in from automation browsers), keep the window open:
  google-chrome-stable --user-data-dir=<a profile dir> --remote-debugging-port=9333 https://aistudio.google.com/generate-speech

Single line:
  ais_tts.py --voice Fola --style "hushed storyteller" --text "বাংলা লেখা" --out x.wav
Batch (episode), one line per request:
  ais_tts.py --lines voice/lines.json --cast voice/cast_voices.json --outdir voice/ [--only id1,id2] [--model M] [--redo]
             [--language bn]
    cast_voices.json: {"speaker": {"voice": "Fola", "style": "base delivery for this character"}}
    line style is appended to the speaker's base style. Existing <id>.wav are skipped unless --redo.
Audio returns as 24 kHz mono WAV data: URLs on <audio> elements. Autoplay is muted by an injected listener.

The selectors below match the AI Studio page as it was when this was written; when the page changes, fix them
with `cdp.py eval` / `cdp.py shot` (notes in references/voice-pipeline.md).
"""
import argparse, asyncio, base64, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cdp import session
import envkeys

MUTE_JS = """(()=>{ if(!window.__muted){ document.addEventListener('play', e=>{e.target.muted=true; e.target.pause();}, true); window.__muted=1;} return 1})()"""


async def esc(c):
    for t in ("keyDown", "keyUp"):
        await c.call("Input.dispatchKeyEvent", type=t, key="Escape", code="Escape", windowsVirtualKeyCode=27)


async def ensure_dialog(c):
    # dismiss "Quota limit reached / upgrade" modals that block clicks
    await c.eval("""(()=>{document.querySelectorAll('.cdk-overlay-container mat-dialog-container button, .cdk-overlay-container [role=dialog] button').forEach(b=>{if(['close','Close'].includes(b.innerText.trim())||/close/i.test(b.getAttribute('aria-label')||'')) b.click()}); return 1})()""")
    await asyncio.sleep(0.5)
    ok = await c.eval("!!document.querySelector('textarea[aria-label=\"Speech block text\"]')")
    if not ok:
        await c.eval("location.href='https://aistudio.google.com/generate-speech'")
        await asyncio.sleep(6)
        await c.eval("""(()=>{const d=[...document.querySelectorAll('*')].find(e=>e.innerText&&e.innerText.trim()=='Create new dialog'&&e.children.length<3); (d.closest('button,a,[role=button],mat-card')||d).click(); return 1})()""")
        await asyncio.sleep(3)
    await c.eval(MUTE_JS)


async def current_voice(c):
    return await c.eval("""(()=>{const b=[...document.querySelectorAll('button')].find(b=>b.innerText.includes('Speaker 1')); return b? b.innerText.split('\\n')[0].replace('Speaker 1 - ','').trim():null})()""")


async def set_voice(c, name):
    if (await current_voice(c)) == name:
        return
    await c.eval("[...document.querySelectorAll('button')].find(b=>b.innerText.includes('Speaker 1')).click()")
    await asyncio.sleep(1.5)
    await c.eval("(()=>{const i=document.querySelector('input[aria-label=\"Search voices\"]'); i.focus(); i.select(); return 1})()")
    await c.call("Input.insertText", text=name)
    await asyncio.sleep(2)
    ok = await c.eval(f"""(()=>{{const b=[...document.querySelectorAll('.cdk-overlay-container button')].find(b=>(b.getAttribute('aria-label')||'').replace(' (Current)','')=={json.dumps(name)}); if(b){{b.click(); return 1}} return 0}})()""")
    await asyncio.sleep(1)
    await c.eval("(()=>{const b=document.querySelector('button[aria-label=\"Close panel\"]'); b&&b.click(); return 1})()")
    await asyncio.sleep(1)
    got = await current_voice(c)
    if not ok or got != name:
        raise RuntimeError(f"voice select failed: wanted {name}, got {got}")


async def click_xy(c, xy):
    for t in ("mousePressed", "mouseReleased"):
        await c.call("Input.dispatchMouseEvent", type=t, x=xy[0], y=xy[1], button="left", clickCount=1)


async def current_model(c):
    if not await c.eval("!!document.querySelector('ms-run-settings')"):
        await c.eval("""document.querySelector('button[aria-label="Toggle run settings panel"]').click()"""); await asyncio.sleep(2)
    return await c.eval("""(()=>{const s=[...document.querySelectorAll('ms-run-settings span, span.model-subtitle, span')].find(e=>/^gemini-.*tts/.test(e.textContent.trim())&&!e.closest('.cdk-overlay-container')&&!e.closest('ms-model-carousel-row')); return s? s.textContent.trim():null})()""")


async def set_model(c, model):
    """Switch TTS model (each model has its own free daily quota in the playground)."""
    opened = await c.eval("!!document.querySelector('ms-run-settings')&&document.querySelector('ms-run-settings').offsetParent!==null")
    if not opened:
        await c.eval("document.querySelector('button[aria-label=\"Toggle run settings panel\"]').click()"); await asyncio.sleep(2)
    if (await current_model(c)) == model:
        return
    xy = await c.eval("""(()=>{const s=[...document.querySelectorAll('span')].find(e=>/^Gemini .*TTS/i.test(e.textContent.trim())&&!e.closest('ms-model-carousel-row')); const b=s.getBoundingClientRect(); return [b.x+b.width/2,b.y+b.height/2]})()""")
    await click_xy(c, xy); await asyncio.sleep(3)
    xy = await c.eval("""(()=>{const b=[...document.querySelectorAll('button,[role=tab]')].find(b=>b.innerText.trim()=='Audio'); const x=b.getBoundingClientRect(); return [x.x+x.width/2,x.y+x.height/2]})()""")
    await click_xy(c, xy); await asyncio.sleep(2)
    xy = await c.eval(f"""(()=>{{const s=[...document.querySelectorAll('ms-model-carousel-row span.model-subtitle')].find(e=>e.textContent.trim()=={json.dumps(model)}); const bt=s.closest('button'); bt.scrollIntoView({{block:'center'}}); const b=bt.getBoundingClientRect(); return [b.x+b.width/2,b.y+b.height/2]}})()""")
    await click_xy(c, xy); await asyncio.sleep(3)
    got = await current_model(c)
    if got != model:
        raise RuntimeError(f"model switch failed: {got}")


async def set_style(c, style):
    if not await c.eval("""!!document.querySelector('button[aria-label="Style"]')"""):
        # older TTS models (3.1 / 2.5) show a "Scene" textarea instead of the Style chip
        if await c.eval("""!!document.querySelector('textarea[aria-label="Scene"]')"""):
            await c.eval("""(()=>{const t=document.querySelector('textarea[aria-label="Scene"]'); t.focus(); t.select(); return 1})()""")
            await c.call("Input.dispatchKeyEvent", type="keyDown", key="Delete", code="Delete", windowsVirtualKeyCode=46)
            await c.call("Input.dispatchKeyEvent", type="keyUp", key="Delete", code="Delete", windowsVirtualKeyCode=46)
            if style:
                await c.call("Input.insertText", text=style)
            await asyncio.sleep(0.5)
        return
    await c.eval("document.querySelector('button[aria-label=\"Style\"]').click()")
    await asyncio.sleep(1)
    await c.eval("(()=>{const t=document.querySelector('textarea[aria-label=\"Describe the voice style\"]'); t.focus(); t.select(); return 1})()")
    await c.call("Input.dispatchKeyEvent", type="keyDown", key="Delete", code="Delete", windowsVirtualKeyCode=46)
    await c.call("Input.dispatchKeyEvent", type="keyUp", key="Delete", code="Delete", windowsVirtualKeyCode=46)
    if style:
        await c.call("Input.insertText", text=style)
    await asyncio.sleep(0.5)
    await esc(c)
    await asyncio.sleep(0.5)


async def set_text(c, text):
    await c.eval("(()=>{const t=document.querySelector('textarea[aria-label=\"Speech block text\"]'); t.focus(); t.select(); return 1})()")
    await c.call("Input.dispatchKeyEvent", type="keyDown", key="Delete", code="Delete", windowsVirtualKeyCode=46)
    await c.call("Input.dispatchKeyEvent", type="keyUp", key="Delete", code="Delete", windowsVirtualKeyCode=46)
    await c.call("Input.insertText", text=text)
    await asyncio.sleep(0.5)
    got = await c.eval("document.querySelector('textarea[aria-label=\"Speech block text\"]').value")
    if got.strip() != text.strip():
        raise RuntimeError("text did not stick")


AUDIO_JS = "[...document.querySelectorAll('audio')].map(a=>a.src).filter(s=>s.startsWith('data:audio')).sort((a,b)=>b.length-a.length)[0]||''"


async def run_once(c, timeout=180):
    before = await c.eval(AUDIO_JS)
    await c.eval("[...document.querySelectorAll('button')].find(b=>b.innerText.trim().startsWith('Run')).click()")
    t0 = time.time()
    while time.time() - t0 < timeout:
        await asyncio.sleep(2)
        src = await c.eval(AUDIO_JS)
        if src and src != before and len(src) > 20000:
            await asyncio.sleep(1)
            src2 = await c.eval(AUDIO_JS)
            if src2 == src:
                return base64.b64decode(src.split(",", 1)[1])
        err = await c.eval("""(()=>{const e=[...document.querySelectorAll('ms-callout,.mat-mdc-snack-bar-container,[role=alert]')].map(e=>e.innerText).join(' | '); return e.slice(0,300)})()""")
        if err and "quota" in err.lower():
            await c.eval("(()=>{[...document.querySelectorAll('button')].filter(b=>b.innerText.trim()=='close'&&b.closest('ms-callout,[role=alert],.mat-mdc-snack-bar-container')).forEach(b=>b.click()); return 1})()")
            raise QuotaError("AI Studio quota: " + err[:160])
        if err and any(k in err.lower() for k in ("error", "limit", "failed", "try again")):
            raise RuntimeError("AI Studio: " + err)
    raise TimeoutError("no audio")


class QuotaError(RuntimeError): pass


async def gen(c, voice, style, text, out, model=None):
    await ensure_dialog(c)
    if model:
        await set_model(c, model)
    await set_voice(c, voice)
    await set_style(c, style)
    await set_text(c, text)
    wav = await run_once(c)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    open(out, "wb").write(wav)
    return len(wav) / 48000.0  # 24 kHz 16-bit mono


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--voice"); ap.add_argument("--style", default=""); ap.add_argument("--text"); ap.add_argument("--out")
    ap.add_argument("--lines"); ap.add_argument("--cast"); ap.add_argument("--outdir")
    ap.add_argument("--only", default=""); ap.add_argument("--model", default=None); ap.add_argument("--redo", action="store_true")
    ap.add_argument("--language", default="bn", help="picks text_<lang> when a line has no 'text' field")
    a = ap.parse_args()

    async def go(c):
        if a.lines:
            lines = json.load(open(a.lines, encoding="utf-8")); cast = json.load(open(a.cast, encoding="utf-8"))
            only = set(filter(None, a.only.split(",")))
            # group by speaker to minimise voice switching, keep order inside
            todo = [l for l in lines if (not only or l["id"] in only) and (a.redo or not os.path.exists(os.path.join(a.outdir, l["id"] + ".wav")))]
            todo.sort(key=lambda l: (l["speaker"], l["id"]))
            print(f"{len(todo)} lines to generate", flush=True)
            for i, l in enumerate(todo):
                cv = cast[l["speaker"]]
                style = ", ".join(s for s in (cv.get("style", ""), l.get("style", "")) if s)
                out = os.path.join(a.outdir, l["id"] + ".wav")
                for attempt in range(3):
                    try:
                        d = await gen(c, cv["voice"], style, envkeys.line_text(l, a.language), out, a.model)
                        print(f"[{i+1}/{len(todo)}] {l['id']} {l['speaker']} {cv['voice']} {d:.1f}s", flush=True)
                        break
                    except QuotaError as e:
                        print("QUOTA", e, flush=True); return
                    except Exception as e:
                        print(f"  retry {l['id']}: {e}", flush=True)
                        await esc(c); await asyncio.sleep(10 * (attempt + 1))
                else:
                    print(f"FAILED {l['id']}", flush=True)
        else:
            d = await gen(c, a.voice, a.style, a.text, a.out, a.model)
            print(f"{a.out} {d:.1f}s")
    asyncio.run(session(go))


if __name__ == "__main__":
    main()
