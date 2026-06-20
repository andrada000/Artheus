"""Notifications: desktop (notify-send, great on Omarchy/Hyprland) + console."""

from __future__ import annotations

import shutil
import subprocess

from .models import Listing

# ANSI colors for the terminal output.
_GREEN = "\033[92m"
_YELLOW = "\033[93m"
_DIM = "\033[2m"
_BOLD = "\033[1m"
_RESET = "\033[0m"


def _has_notify_send() -> bool:
    return shutil.which("notify-send") is not None


def desktop_notify(title: str, body: str, url: str = "") -> None:
    if not _has_notify_send():
        return
    try:
        subprocess.run(
            ["notify-send", "-a", "Ricardo Tracker", "-u", "normal", title, body],
            check=False, timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        pass


def format_listing(listing: Listing, show_notes: bool = True) -> str:
    r = listing.result
    price = f"{listing.price_chf:.0f} CHF" if listing.price_chf is not None else "precio ?"
    head = f"{_BOLD}{listing.title}{_RESET}  {_GREEN}{price}{_RESET}"
    lines = [head, f"  {_DIM}{listing.url}{_RESET}"]
    if r and r.matched:
        lines.append(f"  ✅ {', '.join(r.matched)}")
    if show_notes and r and r.notes:
        lines.append(f"  {_YELLOW}⚠  {', '.join(r.notes)}{_RESET}")
    if r and r.rejected:
        lines.append(f"  ❌ {', '.join(r.rejected)}")
    return "\n".join(lines)


def announce_match(listing: Listing) -> None:
    """Print a match and fire a desktop notification."""
    print(format_listing(listing))
    print()
    body = listing.url
    if listing.result and listing.result.matched:
        body = ", ".join(listing.result.matched) + "\n" + listing.url
    price = f"{listing.price_chf:.0f} CHF" if listing.price_chf is not None else ""
    desktop_notify(f"💻 {listing.title[:60]} — {price}", body, listing.url)
