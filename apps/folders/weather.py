"""Fast, exact METAR/TAF retrieval: cached per station, and only the latest report per station is kept."""
import re


HEAD = re.compile(r"^(?:TAF|METAR|SPECI)\b")
ISSUE = re.compile(r"\b(\d{6}Z)\b")


def split_reports(raw):
    """Group raw text into reports; continuation lines (BECMG/TEMPO/PROB) stay with their report."""
    reports, cur = [], []
    for line in raw.replace("\r", "").split("\n"):
        if not line.strip():
            continue
        if HEAD.match(line.strip()) and cur:
            reports.append("\n".join(cur)); cur = []
        cur.append(line.rstrip())
    if cur:
        reports.append("\n".join(cur))
    return reports


def latest_per_station(raw):
    """The source may return several bulletins per station (amendments / history).
    Keep only the newest per station; text is returned untouched so it matches the source exactly."""
    best = {}
    for rep in split_reports(raw):
        toks = rep.split()
        i = 1
        while i < len(toks) and toks[i] in ("AMD", "COR", "RTD"):
            i += 1
        stn = toks[i] if len(toks) > i else "?"
        m = ISSUE.search(rep)
        key = m.group(1) if m else ""
        if stn not in best or key >= best[stn][0]:
            best[stn] = (key, rep)
    return [r for _, r in best.values()]


def fetch(kind, icao):
    """kind: 'metar' or 'taf'. Returns the report text or '' when the source has none."""
    import requests
    from django.conf import settings
    from django.core.cache import cache
    icao = icao.strip().upper()
    ck = f"wx:{kind}:{icao}"
    hit = cache.get(ck)
    if hit is not None:
        return hit
    url = (settings.METAR_URL if kind == "metar" else settings.TAF_URL).format(icao=icao)
    r = requests.get(url, timeout=6)
    r.raise_for_status()
    text = "\n".join(latest_per_station(r.text))
    cache.set(ck, text, settings.WEATHER_CACHE_SECONDS)
    return text


def fetch_many(kind, stations):
    import requests
    out = []
    for s in stations:
        try:
            t = fetch(kind, s)
        except requests.RequestException:
            t = f"{kind.upper()} {s} - source unavailable"
        if t:
            out.append(t)
    return "\n\n".join(out)
