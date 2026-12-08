#!/usr/bin/env python3
"""Fetch US IPA for a word list from Youdao's public dictionary JSON.

Build-time helper, optional. Results are cached in the output JSON; rerunning
only fetches missing words. The HTML builder accepts the result with --ipa.

Usage:
    python3 scripts/fetch_ipa.py --words WORDS.txt --out ipa.json
"""

from __future__ import annotations

import argparse
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path


def parse_words(path: Path) -> list[str]:
    words: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        for part in re.split(r"[,;]", line):
            word = part.strip().strip("`").strip()
            if word and word not in words:
                words.append(word)
    return words


def lookup(word: str) -> tuple[str, str]:
    url = "https://dict.youdao.com/jsonapi?q=" + urllib.parse.quote(word)
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
    for _ in range(3):
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                payload = json.loads(response.read().decode("utf-8"))
            ec = (payload.get("ec") or {}).get("word") or [{}]
            simple = (payload.get("simple") or {}).get("word") or [{}]
            us = (ec[0].get("usphone") if ec else "") or (simple[0].get("usphone") if simple else "") or ""
            uk = (ec[0].get("ukphone") if ec else "") or (simple[0].get("ukphone") if simple else "") or ""
            return us.strip(), uk.strip()
        except Exception:
            time.sleep(1.2)
    return "", ""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--words", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--delay", type=float, default=0.7)
    args = parser.parse_args()

    words = parse_words(Path(args.words))
    out = Path(args.out)
    data = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}

    for index, word in enumerate(words, start=1):
        key = word.lower()
        if data.get(key, {}).get("us"):
            continue
        us, uk = lookup(word)
        data[key] = {"us": us, "uk": uk}
        out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"{index}/{len(words)} {word} {us}", flush=True)
        time.sleep(max(0.0, args.delay))

    # Compose missing phrases from their parts.
    for word in words:
        key = word.lower()
        if data.get(key, {}).get("us"):
            continue
        parts = [part for part in re.split(r"[\s\-]+", word) if part]
        if len(parts) < 2:
            continue
        function_words = {"of": "əv", "and": "ænd", "the": "ðə", "to": "tə", "a": "ə"}
        values = []
        for part in parts:
            if part in function_words:
                values.append(function_words[part])
                continue
            if not data.get(part, {}).get("us"):
                us, uk = lookup(part)
                data[part] = {"us": us, "uk": uk}
                time.sleep(max(0.0, args.delay))
            values.append(data.get(part, {}).get("us", "").split(";")[0].strip())
        composed = " ".join(value for value in values if value)
        if composed:
            data[key] = {"us": composed, "uk": ""}
            out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"composed {word} {composed}", flush=True)

    missing = [word for word in words if not data.get(word.lower(), {}).get("us")]
    print(f"done: {len(words)} words, missing {len(missing)}: {', '.join(missing)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
