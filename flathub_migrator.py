#!/usr/bin/env -S uv run
# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///

"""
Flathub Migration Script

Ensures all installed flatpaks are from flathub where possible.
By default runs in dry-run mode. Use --apply to actually perform migrations.
"""

import argparse
import subprocess
import sys
from dataclasses import dataclass


@dataclass
class FlatpakApp:
    """Represents an installed flatpak application."""

    app_id: str
    origin: str
    installation: str  # 'system' or 'user'


def run_command(cmd: list[str], check: bool = True) -> tuple[bool, str, str]:
    """
    Run a command and return success status, stdout, and stderr.

    Args:
        cmd: Command and arguments as a list
        check: Whether to raise on non-zero exit code

    Returns:
        Tuple of (success, stdout, stderr)
    """
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=check)
        return True, result.stdout, result.stderr
    except subprocess.CalledProcessError as e:
        return False, e.stdout, e.stderr
    except FileNotFoundError:
        return False, "", f"Command not found: {cmd[0]}"


def get_installed_flatpaks() -> list[FlatpakApp]:
    """Get list of all installed flatpak applications."""
    apps = []

    # Get system-level installations
    success, stdout, stderr = run_command(
        ["flatpak", "list", "--app", "--columns=application,origin", "--system"],
        check=False,
    )

    if success:
        for line in stdout.strip().split("\n"):
            if line and "\t" in line:
                parts = line.split("\t")
                if len(parts) >= 2:
                    apps.append(
                        FlatpakApp(
                            app_id=parts[0].strip(),
                            origin=parts[1].strip(),
                            installation="system",
                        )
                    )
    elif stderr:
        print(
            f"Warning: Could not list system flatpaks: {stderr.strip()}",
            file=sys.stderr,
        )

    # Get user-level installations
    success, stdout, stderr = run_command(
        ["flatpak", "list", "--app", "--columns=application,origin", "--user"],
        check=False,
    )

    if success:
        for line in stdout.strip().split("\n"):
            if line and "\t" in line:
                parts = line.split("\t")
                if len(parts) >= 2:
                    apps.append(
                        FlatpakApp(
                            app_id=parts[0].strip(),
                            origin=parts[1].strip(),
                            installation="user",
                        )
                    )
    elif stderr:
        print(
            f"Warning: Could not list user flatpaks: {stderr.strip()}", file=sys.stderr
        )

    return apps


def get_flathub_apps() -> set[str]:
    """Get set of all application IDs available on flathub."""
    success, stdout, stderr = run_command(
        ["flatpak", "remote-ls", "flathub", "--app", "--columns=application"],
        check=False,
    )

    if not success:
        print(f"Error: Could not list flathub apps: {stderr.strip()}", file=sys.stderr)
        return set()

    apps = set()
    for line in stdout.strip().split("\n"):
        if line:
            apps.add(line.strip())

    return apps


def check_flathub_remote_exists() -> bool:
    """Check if flathub remote is configured."""
    success, stdout, _ = run_command(
        ["flatpak", "remotes", "--columns=name"], check=False
    )

    if not success:
        return False

    return "flathub" in stdout.lower()


def migrate_app(app: FlatpakApp) -> tuple[bool, str]:
    """
    Migrate a flatpak app from its current remote to flathub.

    Args:
        app: The FlatpakApp to migrate

    Returns:
        Tuple of (success, error_message)
    """
    # Uninstall from current remote
    print(f"  Uninstalling {app.app_id} from {app.origin}...")
    success, _stdout, stderr = run_command(
        ["flatpak", "uninstall", app.app_id, f"--{app.installation}", "-y"], check=False
    )

    if not success:
        return False, f"Failed to uninstall: {stderr.strip()}"

    # Install from flathub
    print(f"  Installing {app.app_id} from flathub...")
    success, _stdout, stderr = run_command(
        ["flatpak", "install", "flathub", app.app_id, f"--{app.installation}", "-y"],
        check=False,
    )

    if not success:
        return False, f"Failed to install from flathub: {stderr.strip()}"

    return True, ""


def perform_migrations(migrations: list[FlatpakApp]) -> tuple[int, int]:
    """
    Perform the actual migrations.

    Args:
        migrations: List of apps to migrate

    Returns:
        Tuple of (success_count, failure_count)
    """
    success_count = 0
    failure_count = 0

    print("Starting migrations...")
    print("=" * 50)
    print()

    for i, app in enumerate(migrations, 1):
        print(f"[{i}/{len(migrations)}] Migrating {app.app_id}")
        print(f"  From: {app.origin} ({app.installation})")
        print(f"  To: flathub ({app.installation})")

        success, error_msg = migrate_app(app)

        if success:
            print(f"  ✓ Successfully migrated {app.app_id}")
            success_count += 1
        else:
            print(f"  ✗ Failed to migrate {app.app_id}: {error_msg}", file=sys.stderr)
            failure_count += 1

        print()

    return success_count, failure_count


def main():
    """Main script logic."""
    parser = argparse.ArgumentParser(
        description="Migrate installed flatpaks to flathub where possible"
    )
    _ = parser.add_argument(
        "--apply",
        action="store_true",
        help="Actually perform the migrations (default is dry-run mode)",
    )
    args = parser.parse_args()

    mode = "Apply mode" if args.apply else "Dry-run mode"
    print(f"Flathub Migration Tool ({mode})")
    print("=" * 50)
    print()

    # Check if flatpak is installed
    success, _, _stderr = run_command(["flatpak", "--version"], check=False)
    if not success:
        print("Error: flatpak is not installed or not in PATH", file=sys.stderr)
        sys.exit(1)

    # Check if flathub remote exists
    if not check_flathub_remote_exists():
        print("Error: flathub remote is not configured", file=sys.stderr)
        print(
            "Add it with: flatpak remote-add --if-not-exists flathub "
            + "https://flathub.org/repo/flathub.flatpakrepo",
            file=sys.stderr,
        )
        sys.exit(1)

    print("Getting installed flatpaks...")
    installed_apps = get_installed_flatpaks()

    if not installed_apps:
        print("No flatpak applications found.")
        sys.exit(0)

    print(f"Found {len(installed_apps)} installed flatpak(s)")
    print()

    print("Checking flathub availability...")
    flathub_apps = get_flathub_apps()

    if not flathub_apps:
        print("Error: Could not retrieve flathub app list", file=sys.stderr)
        sys.exit(1)

    print(f"Found {len(flathub_apps)} apps available on flathub")
    print()

    # Find apps that need migration
    migrations = []
    already_flathub = []
    not_on_flathub = []

    for app in installed_apps:
        if app.origin.lower() == "flathub":
            already_flathub.append(app)
        elif app.app_id in flathub_apps:
            migrations.append(app)
        else:
            not_on_flathub.append(app)

    # Report results
    print("Analysis Results:")
    print("-" * 50)
    print(f"Already from flathub: {len(already_flathub)}")
    print(f"Can be migrated to flathub: {len(migrations)}")
    print(f"Not available on flathub: {len(not_on_flathub)}")
    print()

    if already_flathub:
        print("✓ Already from flathub:")
        for app in already_flathub:
            print(f"  • {app.app_id} ({app.installation})")
        print()

    if not_on_flathub:
        print("ℹ Not available on flathub:")
        for app in not_on_flathub:
            print(f"  • {app.app_id} from {app.origin} ({app.installation})")
        print()

    if migrations:
        if args.apply:
            # Actually perform the migrations
            print(f"Will migrate {len(migrations)} app(s) to flathub:")
            for app in migrations:
                print(f"  • {app.app_id} from {app.origin} ({app.installation})")
            print()

            success_count, failure_count = perform_migrations(migrations)

            print("Migration Summary:")
            print("-" * 50)
            print(f"Successfully migrated: {success_count}")
            print(f"Failed to migrate: {failure_count}")
            print(f"Total attempted: {len(migrations)}")

            if failure_count > 0:
                sys.exit(1)
        else:
            # Dry-run mode - show what would be done
            print("⚠ Would migrate to flathub:")
            print()
            for app in migrations:
                print(f"  {app.app_id}")
                print(f"    Current: {app.origin} ({app.installation})")
                print("    Actions:")
                print(f"      1. flatpak uninstall {app.app_id} --{app.installation}")
                print(
                    f"      2. flatpak install flathub {app.app_id} --{app.installation}"
                )
                print()

            print(f"Total: {len(migrations)} app(s) would be migrated")
            print()
            print("This is a DRY-RUN. No changes have been made.")
            print(f"To perform these migrations, run: {sys.argv[0]} --apply")
    else:
        print("✓ All flatpaks are already from flathub or not available there.")

    print()
    print("Done!")


if __name__ == "__main__":
    main()
