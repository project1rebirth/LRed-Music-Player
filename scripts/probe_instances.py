#!/usr/bin/env python3
"""Live-разведка: какие инстансы Cobalt/Invidious/Piped реально живы сейчас."""
import json
import concurrent.futures as cf
import requests

VID = "dQw4w9WgXcQ"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

COBALT = ["https://api.cobalt.tools", "https://cobalt.canine.tools",
          "https://api.cobalt.best", "https://cobalt.auj.fp.st",
          "https://api.dwnld.nvf.kr", "https://cobalt-api.ayo.tf",
          "https://api.cimput.net", "https://co.wuk.sh"]
INVIDIOUS = ["https://yewtu.be", "https://invidious.nerdvpn.de",
             "https://iv.ggtyler.dev", "https://invidious.f5.si",
             "https://invidious.privacyredirect.com", "https://iv.melmac.space",
             "https://invidious.jing.rocks", "https://inv.tux.pizza"]
PIPED = ["https://pipedapi.kavin.rocks", "https://pipedapi.adminforge.de",
         "https://api.piped.private.coffee", "https://pipedapi.darkness.services",
         "https://piped-api.lunar.icu", "https://pipedapi.drgns.space"]


def probe_cobalt(base):
    try:
        r = requests.post(base + "/", json={"url": f"https://youtu.be/{VID}",
                                            "downloadMode": "audio", "audioFormat": "mp3"},
                          headers={**UA, "Accept": "application/json",
                                   "Content-Type": "application/json"}, timeout=12)
        try:
            d = r.json()
        except Exception:
            return base, r.status_code, "html/body"
        code = (d.get("error") or {}).get("code") if isinstance(d.get("error"), dict) else d.get("error")
        return base, r.status_code, f"{d.get('status')} {code or ''}".strip()
    except Exception as e:
        return base, None, type(e).__name__


def probe_invidious(base):
    try:
        r = requests.get(f"{base}/api/v1/videos/{VID}?fields=videoId,adaptiveFormats",
                         headers=UA, timeout=12)
        if r.status_code == 200:
            d = r.json()
            n = len(d.get("adaptiveFormats") or [])
            return base, 200, f"ok, formats={n}"
        return base, r.status_code, (r.text[:40] or "")
    except Exception as e:
        return base, None, type(e).__name__


def probe_piped(base):
    try:
        r = requests.get(f"{base}/streams/{VID}", headers=UA, timeout=12)
        if r.status_code == 200:
            d = r.json()
            n = len(d.get("audioStreams") or [])
            return base, 200, f"ok, audioStreams={n}"
        return base, r.status_code, (r.text[:40] or "")
    except Exception as e:
        return base, None, type(e).__name__


def main():
    with cf.ThreadPoolExecutor(12) as ex:
        co = list(ex.map(probe_cobalt, COBALT))
        inv = list(ex.map(probe_invidious, INVIDIOUS))
        pip = list(ex.map(probe_piped, PIPED))
    print("== COBALT ==")
    for b, s, info in co:
        print(f"  {b:38} HTTP={s} {info}")
    print("== INVIDIOUS ==")
    for b, s, info in inv:
        print(f"  {b:44} HTTP={s} {info}")
    print("== PIPED ==")
    for b, s, info in pip:
        print(f"  {b:38} HTTP={s} {info}")


if __name__ == "__main__":
    main()
