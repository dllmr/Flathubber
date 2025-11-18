# Flathubber

A Python utility to ensure all your installed Flatpaks are from Flathub whenever possible.

## Overview

Flathubber scans your system for installed Flatpak applications and identifies those that were installed from remotes other than Flathub. For any apps that are available on Flathub, it can migrate them by uninstalling the current version and reinstalling from Flathub.

## Features

- Scans both system-level and user-level Flatpak installations
- Identifies apps not installed from Flathub
- Checks if each app is available on Flathub
- Dry-run mode by default (safe to run without making changes)
- Preserves user data during migration
- Reports errors but continues with remaining apps
- Clear progress reporting during migrations

## Prerequisites

- Python 3.12 or higher
- [uv](https://github.com/astral-sh/uv) package manager
- Flatpak installed and configured
- Flathub remote configured

### Installing uv

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### Configuring Flathub

If you don't have Flathub configured, add it with:

```bash
flatpak remote-add --if-not-exists flathub https://flathub.org/repo/flathub.flatpakrepo
```

## Installation

Clone this repository:

```bash
git clone https://github.com/dllmr/flathubber.git
cd flathubber
```

Make the script executable (optional):

```bash
chmod +x flathub_migrator.py
```

## Usage

### Dry-run Mode (Default)

See what would be migrated without making any changes:

```bash
uv run flathub_migrator.py
```

Or if you made it executable:

```bash
./flathub_migrator.py
```

### Apply Mode

Actually perform the migrations:

```bash
uv run flathub_migrator.py --apply
```

### Help

```bash
uv run flathub_migrator.py --help
```

## Example Output

```
Flathub Migration Tool (Dry-run mode)
==================================================

Getting installed flatpaks...
Found 15 installed flatpak(s)

Checking flathub availability...
Found 2847 apps available on flathub

Analysis Results:
--------------------------------------------------
Already from flathub: 12
Can be migrated to flathub: 2
Not available on flathub: 1

✓ Already from flathub:
  • org.mozilla.firefox (system)
  • com.spotify.Client (user)
  ...

⚠ Would migrate to flathub:

  com.example.App
    Current: fedora (system)
    Actions:
      1. flatpak uninstall com.example.App --system
      2. flatpak install flathub com.example.App --system

Total: 2 app(s) would be migrated

This is a DRY-RUN. No changes have been made.
To perform these migrations, run: flathub_migrator.py --apply

Done!
```

## How It Works

1. Queries Flatpak for all installed applications (both system and user level)
2. Retrieves the list of available apps from Flathub
3. Identifies installed apps that:
   - Are already from Flathub (no action needed)
   - Are not from Flathub but available on Flathub (can be migrated)
   - Are not available on Flathub (cannot be migrated)
4. In apply mode, uninstalls each migratable app and reinstalls from Flathub
5. Reports success/failure for each migration and continues with remaining apps

## Safety

- **Dry-run by default**: The script will not make any changes unless you explicitly use `--apply`
- **User data preservation**: Flatpak automatically preserves app data when reinstalling the same app ID
- **Error handling**: If a migration fails, the script reports the error and continues with remaining apps
- **Installation level preservation**: Apps installed at system level stay at system level, same for user level

## Contributing

Contributions are welcome! Please feel free to submit issues or pull requests.

## License

MIT License - feel free to use and modify as needed.

## Troubleshooting

### "flatpak is not installed or not in PATH"

Make sure Flatpak is installed on your system. Install it using your distribution's package manager.

### "flathub remote is not configured"

Add the Flathub remote:

```bash
flatpak remote-add --if-not-exists flathub https://flathub.org/repo/flathub.flatpakrepo
```

### Permission errors

Some operations may require sudo depending on whether you're migrating system-level or user-level apps. System-level apps will require appropriate permissions.
