# Weekly refresh

Runs `claimcheck refresh` every Monday at 9:00 and shows a notification when claims need a recheck.

macOS:
1. Copy `com.example.claimcheck-refresh.plist` to `~/Library/LaunchAgents/`, rename it, and replace the two ABSOLUTE paths.
2. `launchctl load ~/Library/LaunchAgents/<your file>.plist`

Linux or CI: run `bash refresh.sh /path/to/project` from cron, or from a scheduled GitHub Actions workflow. Exit code 3 from `claimcheck refresh` means claims are waiting for confirmation.

The Mac must be awake at that time. If it was asleep, launchd runs the job when it wakes.
