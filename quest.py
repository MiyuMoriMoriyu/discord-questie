import ctypes
import json
import os
import shlex
import shutil
import subprocess
import sys
import time
import urllib.request
import winreg
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache" / "detectable.json"
STUB_SRC = ROOT / "src" / "stub.cs"
STUB = ROOT / "cache" / "stub.exe"
PLACED = ROOT / "cache" / "placed.txt"
GAMES = ROOT / "games"
STAND_IN = "quest-stand-in.exe"
STEAM_UNINSTALL = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\Steam App "
STEAM_APPS = "Software\\Valve\\Steam\\Apps\\"
API = "https://discord.com/api/v9/applications/detectable"
DOTNET = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Microsoft.NET"
CSC = next((p for p in (DOTNET / f / "v4.0.30319" / "csc.exe" for f in ("Framework64", "Framework")) if p.exists()), None)

GREY, WHITE, GREEN, RED, DIM, RESET = "\033[37m", "\033[97m", "\033[92m", "\033[91m", "\033[90m", "\033[0m"


def say(text, colour=GREY):
    print(f"{colour}{text}{RESET}")


def load_games():
    fresh = CACHE.exists() and time.time() - CACHE.stat().st_mtime < 6 * 3600
    if not fresh:
        try:
            req = urllib.request.Request(API, headers={"User-Agent": "Mozilla/5.0"})
            data = urllib.request.urlopen(req, timeout=20).read()
            json.loads(data)
            CACHE.parent.mkdir(exist_ok=True)
            CACHE.write_bytes(data)
        except Exception as e:
            if not CACHE.exists():
                say(f"  Could not get Discord's game list: {e}", RED)
                return None
            say("  Could not refresh Discord's game list, using the saved one.", DIM)
    return json.loads(CACHE.read_text(encoding="utf-8"))


def pick_exe(app):
    exes = [e for e in app.get("executables") or [] if e.get("os") == "win32" and e["name"].lower().endswith(".exe")]
    exes.sort(key=lambda e: (e.get("is_launcher", False), e["name"].startswith(">")))
    return exes[0] if exes else None


def steam_ids(app):
    return [str(s.get("id", "")) for s in app.get("third_party_skus") or []
            if s.get("distributor") == "steam" and str(s.get("id", "")).isdigit()]


def steam_folder(app):
    for sku_id in steam_ids(app):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, STEAM_APPS + sku_id) as key:
                if winreg.QueryValueEx(key, "Installed")[0] != 1:
                    continue
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, STEAM_UNINSTALL + sku_id, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
                folder = Path(winreg.QueryValueEx(key, "InstallLocation")[0])
        except OSError:
            continue
        if folder.is_absolute() and folder.is_dir():
            return folder
    return None


def sweep():
    if not PLACED.exists():
        return
    left = []
    for line in PLACED.read_text(encoding="utf-8").splitlines():
        path = Path(line)
        if path.name != STAND_IN:
            continue
        try:
            path.unlink(missing_ok=True)
        except OSError:
            left.append(line)
    PLACED.write_text("".join(f"{line}\n" for line in left), encoding="utf-8")


def remember(path):
    PLACED.parent.mkdir(exist_ok=True)
    with PLACED.open("a", encoding="utf-8") as f:
        f.write(f"{path}\n")


def cleanup_after(pid, path):
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.restype = ctypes.c_void_p
    kernel32.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
    kernel32.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
    handle = kernel32.OpenProcess(0x00100000, False, pid)
    if handle:
        kernel32.WaitForSingleObject(handle, 0xFFFFFFFF)
        kernel32.CloseHandle(handle)
    path = Path(path)
    if path.name != STAND_IN:
        return
    for _ in range(40):
        try:
            path.unlink(missing_ok=True)
            return
        except OSError:
            time.sleep(0.5)


def ensure_stub():
    if STUB.exists() and STUB.stat().st_mtime >= STUB_SRC.stat().st_mtime:
        return True
    if CSC is None:
        say("  Could not find the .NET Framework 4 compiler (csc.exe) that comes with Windows.", RED)
        return False
    STUB.parent.mkdir(exist_ok=True)
    r = subprocess.run([str(CSC), "/nologo", "/optimize", f"/out:{STUB}", str(STUB_SRC)], capture_output=True, text=True)
    if r.returncode != 0:
        say("  Could not build the stand-in program:", RED)
        say(r.stdout.strip(), DIM)
        return False
    return True


def search(apps, query):
    q = query.lower()
    hits = []
    for a in apps:
        names = [a["name"].lower()] + [x.lower() for x in a.get("aliases") or []]
        if q in names:
            rank = 0
        elif any(n.startswith(q) for n in names):
            rank = 1
        elif any(q in n for n in names):
            rank = 2
        else:
            continue
        hits.append((rank, len(a["name"]), a["name"].lower(), a))
    hits.sort(key=lambda h: h[:3])
    return [h[3] for h in hits[:10]]


def launch(app):
    exe = pick_exe(app)
    parts = exe["name"].lstrip(">").split("/")
    target = GAMES.joinpath(app["id"], *parts).resolve()
    if not target.is_relative_to(GAMES) or not target.name.lower().endswith(".exe"):
        say(f"  Discord's entry for {app['name']} looks wrong, skipped.", RED)
        return
    folder = target.parent
    folder.mkdir(parents=True, exist_ok=True)
    try:
        shutil.copyfile(STUB, target)
    except PermissionError:
        say(f"  {app['name']} is already running.", RED)
        return
    env = dict(os.environ, QUEST_GAME=app["name"])
    try:
        args = shlex.split(exe.get("arguments") or "", posix=False)
    except ValueError:
        args = []
    subprocess.Popen([str(target), *args], cwd=folder, env=env, creationflags=subprocess.CREATE_NEW_CONSOLE)
    say(f"  Started {app['name']} ({'/'.join(parts)}).", GREEN)
    say("  Keep its window open until Discord says the quest is done, then close it.", DIM)


def launch_in_steam(app, folder):
    target = folder / STAND_IN
    placed = PLACED.read_text(encoding="utf-8").splitlines() if PLACED.exists() else []
    if target.exists() and str(target) not in placed:
        say(f"  {folder} already has a {STAND_IN} that this tool didn't put there. Left it alone.", RED)
        return
    try:
        shutil.copyfile(STUB, target)
    except PermissionError:
        if target.exists():
            say(f"  {app['name']} is already running.", RED)
        else:
            say(f"  Can't write to {folder}.", RED)
        return
    remember(target)
    env = dict(os.environ, QUEST_GAME=app["name"])
    try:
        proc = subprocess.Popen([str(target)], cwd=folder, env=env, creationflags=subprocess.CREATE_NEW_CONSOLE)
    except OSError as e:
        target.unlink(missing_ok=True)
        say(f"  Could not start the stand-in: {e}", RED)
        return
    subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--cleanup", str(proc.pid), str(target)],
                     creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)
    say(f"  Started {app['name']} from its Steam folder.", GREEN)
    say("  Keep its window open until Discord says the quest is done, then close it.", DIM)
    say("  Closing it deletes the stand-in again. Don't start the real game while it runs.", DIM)


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    os.system("")
    os.system("title Quest Completer")
    print()
    say("  Quest Completer", WHITE)
    say("  Fakes a game for Discord's \"play for X minutes\" quests. Accept the quest in Discord first.", DIM)
    print()
    sweep()
    apps = load_games()
    if apps is None or not ensure_stub():
        input("  Press Enter to close.")
        return
    say(f"  {sum(1 for a in apps if pick_exe(a)):,} games can be faked.", DIM)
    while True:
        print()
        query = input(f"{WHITE}  Game name (Enter to quit): {RESET}").strip()
        if not query:
            return
        hits = search(apps, query)
        if not hits:
            say("  No game by that name in Discord's list.", RED)
            continue
        for i, a in enumerate(hits, 1):
            if pick_exe(a):
                say(f"  {i:>2}. {a['name']}")
            elif steam_folder(a):
                say(f"  {i:>2}. {a['name']}  (from its Steam folder)")
            else:
                say(f"  {i:>2}. {a['name']}  (can't be faked)", DIM)
        choice = input(f"{WHITE}  Pick a number (Enter for 1): {RESET}").strip() or "1"
        if not choice.isdigit() or not 1 <= int(choice) <= len(hits):
            say("  Not one of the numbers.", RED)
            continue
        app = hits[int(choice) - 1]
        if pick_exe(app):
            launch(app)
        elif folder := steam_folder(app):
            launch_in_steam(app, folder)
        elif steam_ids(app):
            say(f"  Discord spots {app['name']} only by its Steam install folder, and it isn't installed.", RED)
            say("  Install it on Steam (or run the real game) and try again.", DIM)
        else:
            say(f"  Discord has no program name for {app['name']}: it spots it through its own launcher.", RED)
            say("  Run the real game instead.", DIM)


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--cleanup":
        cleanup_after(int(sys.argv[2]), sys.argv[3])
        sys.exit(0)
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        sys.exit(0)
