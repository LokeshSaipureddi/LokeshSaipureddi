"""Refreshes the weather, stats card and timestamp in README.md. Standard library only."""
import json, os, re, urllib.request
from collections import Counter
from datetime import datetime
from html import escape
from zoneinfo import ZoneInfo

# Change these three (and the README heading) to use another city.
LAT, LON, TZ = 35.78, -78.64, "America/New_York"

OWNER = os.environ["GITHUB_REPOSITORY_OWNER"]
WMO = {0: "☀️ clear", 1: "🌤️ mostly clear", 2: "⛅ partly cloudy", 3: "☁️ cloudy", 45: "🌫️ fog", 48: "🌫️ icy fog"}


def get(url):
    headers = {"User-Agent": OWNER}
    if "api.github.com" in url and os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return json.load(r)


def sky(code):
    if code in WMO: return WMO[code]
    if code < 60: return "🌦️ drizzle"
    if code < 70 or 80 <= code < 83: return "🌧️ rain"
    if code < 80 or code in (85, 86): return "❄️ snow"
    return "⛈️ thunderstorm"


def weather():
    d = get(f"https://api.open-meteo.com/v1/forecast?latitude={LAT}&longitude={LON}"
            "&current=temperature_2m,relative_humidity_2m,weather_code&daily=sunrise,sunset"
            f"&temperature_unit=fahrenheit&forecast_days=1&timezone={TZ}")
    c, day = d["current"], d["daily"]
    clock = lambda s: datetime.fromisoformat(s).strftime("%I:%M %p").lstrip("0")
    f = c["temperature_2m"]
    cells = [sky(c["weather_code"]), f"{f:.0f}°F / {(f - 32) / 1.8:.0f}°C", clock(day["sunrise"][0]),
             clock(day["sunset"][0]), f"{c['relative_humidity_2m']}%"]
    row = lambda tag, xs: "<tr>" + "".join(f"<{tag}>{x}</{tag}>" for x in xs) + "</tr>"
    return ('<table align="center">\n' + row("th", ["Sky", "Temperature", "Sunrise", "Sunset", "Humidity"])
            + "\n" + row("td", cells) + "\n</table>")


def stats():
    user = get(f"https://api.github.com/users/{OWNER}")
    repos, page = [], 1
    while batch := get(f"https://api.github.com/users/{OWNER}/repos?per_page=100&page={page}"):
        repos += [r for r in batch if not r["fork"]]
        page += 1
    langs = Counter()
    for r in repos:
        langs.update(get(r["languages_url"]))
    top, total = langs.most_common(5), sum(langs.values()) or 1
    font = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
    text = lambda x, y, s, c="#fff", size=16, a="start": (
        f'<text x="{x}" y="{y}" fill="{c}" font-size="{size}" text-anchor="{a}">{escape(str(s))}</text>')
    out = ""
    numbers = [("Public repos", user["public_repos"]), ("Stars earned", sum(r["stargazers_count"] for r in repos)),
               ("Followers", user["followers"]), ("On GitHub since", user["created_at"][:4])]
    for i, (k, v) in enumerate(numbers):
        out += text(36, 54 + i * 38, k, "#c3b9ee") + text(340, 54 + i * 38, v, "#ffd84d", 20, "end")
    colors = ["#7fe3c4", "#ffc46b", "#ff9db5", "#8fb8ff", "#eef1fb"]
    for i, (name, size) in enumerate(top):
        y, share = 50 + i * 30, size / total
        out += (text(410, y, name, size=14) + f'<rect x="550" y="{y - 12}" width="{max(4, share * 190):.0f}" height="14" rx="2" fill="{colors[i]}">'
                f'<animate attributeName="width" from="0" to="{max(4, share * 190):.0f}" dur="1.2s"/></rect>'
                + text(804, y, f"{share:.0%}", "#c3b9ee", 14, "end"))
    with open("assets/stats.svg", "w", encoding="utf-8") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 200" role="img" font-family="{font}">'
                f'<title>GitHub stats</title><rect width="840" height="200" rx="12" fill="#2d2456"/>{out}</svg>')


def fill(readme, tag, content):
    return re.sub(f"(<!--{tag}-->).*?(<!--/{tag}-->)", lambda m: m[1] + content + m[2], readme, flags=re.S)


if __name__ == "__main__":
    with open("README.md", encoding="utf-8") as f:
        readme = f.read().replace("YOUR_USERNAME", OWNER)
    try:
        readme = fill(readme, "WEATHER", "\n" + weather() + "\n")
    except Exception as e:
        print("Weather skipped:", e)
    try:
        stats()
    except Exception as e:
        print("Stats skipped:", e)
    now = datetime.now(ZoneInfo(TZ))
    readme = fill(readme, "REFRESH", now.strftime("Last refresh: %A, %B %d at %I:%M %p %Z"))
    with open("README.md", "w", encoding="utf-8") as f:
        f.write(readme)
