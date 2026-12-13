#!/usr/bin/env python3
"""Shared helpers for the voice / QA scripts: API keys and the lines.json text field.

Keys are looked up at RUNTIME, never stored in a script:
  1. the process environment (GEMINI_API_KEY, DEEPGRAM_API_KEY, AISTUDIO2API_BASE, AISTUDIO2API_KEY), then
  2. an env file of NAME=value lines: the path in $ENV_FILE, else ./.env in the current directory if it exists.
Nothing here ever prints a key.
"""
import os

LANG_NAMES = {"bn": "Bengali", "en": "English", "hi": "Hindi", "ur": "Urdu", "ar": "Arabic", "ja": "Japanese",
              "es": "Spanish", "fr": "French", "de": "German", "id": "Indonesian", "ta": "Tamil", "te": "Telugu"}


def env_file():
    p = os.environ.get("ENV_FILE")
    if p:
        return os.path.expanduser(p)
    return ".env" if os.path.exists(".env") else None


def get(name, default=None):
    """Value of a setting: environment first, then the env file.  Returns `default` when it is nowhere."""
    v = os.environ.get(name)
    if v:
        return v
    p = env_file()
    if p and os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            line = line.strip()
            if line.startswith("export "):
                line = line[7:].lstrip()
            if line.startswith(name + "="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return default


def need(name):
    v = get(name)
    if not v:
        raise SystemExit(f"{name} is not set: export it, or put {name}=... in the file named by $ENV_FILE (or ./.env)")
    return v


def line_text(line, lang="bn"):
    """The words to be spoken of one lines.json entry: `text`, else `text_<lang>` (the original files use text_bn)."""
    for k in ("text", "text_" + lang, "text_bn"):
        if line.get(k):
            return line[k]
    raise KeyError(f"line {line.get('id')!r} has no 'text' / 'text_{lang}' field")


def lang_name(lang):
    return LANG_NAMES.get(lang, lang)
