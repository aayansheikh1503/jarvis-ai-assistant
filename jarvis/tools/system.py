"""Computer control tools. Only allow-listed apps can be launched."""
from __future__ import annotations

import os
import platform
import subprocess
import urllib.parse
import webbrowser

from .registry import tool

SYSTEM = platform.system()  # "Windows", "Darwin" or "Linux"

APPS = {
    "Windows": {"notepad": ["notepad"], "calculator": ["calc"], "file explorer": ["explorer"],
                "paint": ["mspaint"], "command prompt": ["cmd", "/c", "start", "cmd"],
                "vs code": ["cmd", "/c", "code"], "chrome": ["cmd", "/c", "start", "chrome"],
                "spotify": ["cmd", "/c", "start", "spotify:"]},
    "Darwin": {"notes": ["open", "-a", "Notes"], "calculator": ["open", "-a", "Calculator"],
               "finder": ["open", "."], "terminal": ["open", "-a", "Terminal"],
               "vs code": ["open", "-a", "Visual Studio Code"], "chrome": ["open", "-a", "Google Chrome"],
               "spotify": ["open", "-a", "Spotify"]},
    "Linux": {"calculator": ["gnome-calculator"], "files": ["xdg-open", "."], "terminal": ["x-terminal-emulator"],
              "vs code": ["code"], "chrome": ["google-chrome"], "text editor": ["gedit"]},
}

SITES = {"youtube": "https://youtube.com", "gmail": "https://mail.google.com", "github": "https://github.com",
         "linkedin": "https://linkedin.com", "leetcode": "https://leetcode.com", "chatgpt": "https://chatgpt.com"}


@tool(f"Open a desktop application. Allowed: {', '.join(sorted({a for m in APPS.values() for a in m}))}.",
      app="application name from the allowed list")
def open_app(app: str) -> dict:
    apps = APPS.get(SYSTEM, {})
    cmd = apps.get(app.lower().strip())
    if not cmd:
        return {"error": f"'{app}' is not in the allowed list for {SYSTEM}: {sorted(apps)}"}
    try:
        subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError as e:
        return {"error": f"could not open {app}: {e}"}
    return {"opened": app}


@tool("Open a website by name (youtube, gmail, github, linkedin, leetcode, chatgpt) or full https URL.",
      site="site name or URL")
def open_website(site: str) -> dict:
    url = SITES.get(site.lower().strip(), site.strip())
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    if urllib.parse.urlparse(url).scheme not in ("http", "https"):
        return {"error": "only web links can be opened"}
    webbrowser.open(url)
    return {"opened": url}


@tool("Search YouTube for a song or video and open the results.", query="what to play or find")
def play_on_youtube(query: str) -> dict:
    url = "https://www.youtube.com/results?search_query=" + urllib.parse.quote_plus(query)
    webbrowser.open(url)
    return {"opened": url}


@tool("Battery, CPU, memory and disk usage of this computer.")
def system_status() -> dict:
    import psutil

    out = {"os": f"{SYSTEM} {platform.release()}", "cpu_percent": psutil.cpu_percent(interval=0.3),
           "memory_percent": psutil.virtual_memory().percent,
           "disk_percent": psutil.disk_usage(os.path.abspath(os.sep)).percent}
    battery = psutil.sensors_battery()
    if battery:
        out["battery_percent"] = round(battery.percent)
        out["charging"] = battery.power_plugged
    return out
