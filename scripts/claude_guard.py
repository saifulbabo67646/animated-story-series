#!/usr/bin/env python3
"""Run a headless `claude -p` job but never let it spill into paid overage ("extra usage").

claude_guard.py <run.jsonl> -- claude -p ... --output-format stream-json --verbose
  * forces --model (default $GUARD_MODEL, else opus) unless the command already has one: always name the model,
    because the CLI default can change and may point at a model whose included quota is already used up
  * streams stdout to <run.jsonl>; watches every rate_limit_event:
      isUsingOverage/overageInUse true, or status "rejected"  -> kill the job (exit 75)
      five_hour / seven_day utilization >= GUARD_MAX (default 0.98) -> kill the job (exit 75)
  * writes <run.jsonl>.guard with the reason, reset times and the session_id so the caller can
    `claude -p "continue" --resume <session_id>` after the reset.
"""
import json, os, signal, subprocess, sys, time

MAX = float(os.environ.get("GUARD_MAX", "0.98"))


def main():
    out = sys.argv[1]
    cmd = sys.argv[sys.argv.index("--") + 1:]
    if "--model" not in cmd:
        cmd[1:1] = ["--model", os.environ.get("GUARD_MODEL", "opus")]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True, start_new_session=True)
    sid, reason = None, None
    with open(out, "a") as f:
        for line in p.stdout:
            f.write(line); f.flush()
            try:
                e = json.loads(line)
            except Exception:
                continue
            sid = e.get("session_id") or sid
            if e.get("type") != "rate_limit_event":
                continue
            ri = e.get("rate_limit_info", {})
            win = ri.get("unifiedWindows", {})
            util = {k: v.get("utilization", 0) for k, v in win.items()}
            if ri.get("isUsingOverage") or ri.get("overageInUse"):
                reason = f"overage in use ({ri.get('rateLimitType')})"
            elif ri.get("status") == "rejected":
                reason = f"limit reached ({ri.get('rateLimitType')})"
            elif any(u >= MAX for u in util.values()):
                reason = f"utilization {util} >= {MAX}"
            if reason:
                json.dump({"reason": reason, "session_id": sid, "info": ri, "time": time.time()}, open(out + ".guard", "w"), indent=1)
                os.killpg(p.pid, signal.SIGTERM)
                time.sleep(3)
                try: os.killpg(p.pid, signal.SIGKILL)
                except ProcessLookupError: pass
                print(f"GUARD STOP: {reason}; session {sid}", flush=True)
                sys.exit(75)
    sys.exit(p.wait())


if __name__ == "__main__":
    main()
