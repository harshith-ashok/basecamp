# Basecamp macOS notification helper

Polls the backend for pending nudges and fires them as native macOS
Notification Center banners via `osascript` (built into macOS — nothing
to install). Deliberately not part of the Docker image; see CLAUDE.md
architecture principle #6.

## Run it directly

```bash
python3 notify.py                     # poll every 60s, forever
python3 notify.py --interval 30       # custom interval
python3 notify.py --url http://localhost:8000 --once   # single poll, for testing
```

## Run it as a background agent (launchd)

1. Copy `notify.plist` to `~/Library/LaunchAgents/com.basecamp.notify.plist`.
2. Edit the `ProgramArguments` path to point at this script's actual
   absolute path on your machine.
3. Load it:

   ```bash
   launchctl load ~/Library/LaunchAgents/com.basecamp.notify.plist
   ```

4. To stop/uninstall:

   ```bash
   launchctl unload ~/Library/LaunchAgents/com.basecamp.notify.plist
   ```

Logs go to `/tmp/basecamp-notify.log` / `.err`.
