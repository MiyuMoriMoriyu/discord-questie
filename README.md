and yeah this works for phoenix or sunbird

it just fakes you having the game open, no injection

# Quest Completer

Finishes Discord's **"play a game for X minutes"** quests without the game. It starts a small stand-in program that Discord takes for the game, so the quest bar fills while the stand-in runs.

It reads Discord's own list of detectable games, so new games show up as soon as Discord adds them. No hand-kept game list.

## It never touches Discord

- No injecting into Discord, no plugins, no console scripts, no changes to Discord's files.
- It never asks for, reads or uses your Discord login or token.
- The only thing it gets from Discord is the public list of detectable games (`discord.com/api/v9/applications/detectable`), which needs no login.
- All it does is start a small program with the right name in the right folder. Discord notices it the same way it notices any game you start.

## Use at your own risk

Faking quests is against Discord's rules for quests. Discord can take back rewards or act on accounts that use tools like this.

## Download

Get **QuestCompleter-1.0.0.zip** from the [latest release](../../releases/latest) and unzip it anywhere.

## What you need

- Windows 10 or 11
- [Python](https://www.python.org/downloads/) 3.9 or newer
- The .NET Framework 4 compiler that comes with Windows (`csc.exe`). The stand-in program is built from `src\stub.cs` the first time you run the tool.

## Use

1. Accept the quest in Discord.
2. Double-click **Quest Completer.cmd**.
3. Type the game's name and pick it from the list. A stand-in window opens.
4. Watch the quest bar in Discord. When the quest is done, close the stand-in window.

## Which games work

The list shows how each game can be faked:

- **Most games:** Discord looks for the game's program name. The stand-in gets that name in the tool's own `games` folder, so nothing needs to be installed.
- **"(from its Steam folder)":** some games, mostly Steam-only ones, have no program name in Discord's list. Discord spots them by their Steam install folder instead, so these only work if the game is **installed on Steam**. The stand-in is placed in the game's folder as `quest-stand-in.exe` and deleted again as soon as its window closes (or the next time the tool starts, if the PC turned off first). **Close it before you start the real game**, especially games with anti-cheat.
- **"(can't be faked)":** Discord only knows these games from the real thing.

Only desktop play quests work. Video, stream, console and Activity quests don't.

Tested on Discord's Windows app. Discord can change how it detects games at any time.

## Files

- `quest.py`: the tool
- `src\stub.cs`: the stand-in program
- `cache\`: Discord's game list (refreshed every 6 hours) and the built stand-in, made on first run
- `games\`: the stand-ins for program-name games, made as you use it
