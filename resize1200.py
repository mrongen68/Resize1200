#!/usr/bin/env python3
"""Resize images so that their longest edge is 1200 pixels.

Intended to be called from a Windows Explorer context menu.

Double-click the executable (or run with no arguments) to register the
context menu entry.  The script will request administrator privileges
automatically via UAC if needed.

Use --uninstall to remove the context menu entry.

Requires Pillow when running from source (``pip install Pillow``).
Pillow is bundled automatically when built with PyInstaller.
"""

import sys
import os
import ctypes
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    print("This script requires Pillow.  Install with: pip install Pillow")
    sys.exit(1)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_exe_path() -> str:
    """Return the path to the running executable (works frozen or plain .py)."""
    if getattr(sys, "frozen", False):
        return sys.executable
    return os.path.abspath(__file__)


def _is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def _relaunch_as_admin(args: str) -> None:
    """Re-launch this executable with the given args under an elevated prompt."""
    exe = _get_exe_path()
    ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, args, None, 1)
    sys.exit(0)


# ---------------------------------------------------------------------------
# Classic context menu (Windows 11)
# ---------------------------------------------------------------------------

# Windows 11 hides legacy shell verbs behind "Show more options".
# Setting this registry key restores the classic full context menu system-wide.
_CLASSIC_MENU_KEY  = r"Software\Classes\CLSID\{86ca1aa0-34aa-4e8b-a509-50c905bae2a2}"
_CLASSIC_MENU_SUB  = "InprocServer32"


def enable_classic_menu() -> None:
    """Restore the Windows 11 classic (legacy) context menu for all apps."""
    import winreg
    key_path = _CLASSIC_MENU_KEY + "\\" + _CLASSIC_MENU_SUB
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, key_path) as k:
        winreg.SetValueEx(k, "", 0, winreg.REG_SZ, "")
    print("Classic context menu enabled.")
    print("You may need to restart Explorer (or sign out and back in) for the")
    print("change to take effect.")


def disable_classic_menu() -> None:
    """Revert to the Windows 11 modern context menu."""
    import winreg
    try:
        key_path = _CLASSIC_MENU_KEY + "\\" + _CLASSIC_MENU_SUB
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, key_path)
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, _CLASSIC_MENU_KEY)
        print("Modern context menu restored.")
    except FileNotFoundError:
        print("Classic menu override was not set.")


# ---------------------------------------------------------------------------
# Context-menu install / uninstall
# ---------------------------------------------------------------------------

def install_context_menu() -> None:
    """Register a Windows Explorer context menu entry pointing at this exe."""
    if not _is_admin():
        print("Administrator privileges are required.  Requesting elevation via UAC...")
        _relaunch_as_admin("--install")
        return  # original (non-elevated) process exits in _relaunch_as_admin

    import winreg

    exe = _get_exe_path()
    shell_key = r"*\shell\Resize1200"
    cmd_key   = r"*\shell\Resize1200\command"

    try:
        with winreg.CreateKeyEx(winreg.HKEY_CLASSES_ROOT, shell_key) as k:
            winreg.SetValueEx(k, "",     0, winreg.REG_SZ, "Resize to 1200px")
            winreg.SetValueEx(k, "Icon", 0, winreg.REG_SZ, exe)

        with winreg.CreateKeyEx(winreg.HKEY_CLASSES_ROOT, cmd_key) as k:
            winreg.SetValueEx(k, "", 0, winreg.REG_SZ, f'"{exe}" "%1" %*')

        print("Context menu entry installed.")
        print(f"Executable: {exe}")
        print()
    except Exception as exc:
        print(f"Installation failed: {exc}")
        input("\nPress Enter to close...")
        return

    # Windows 11: offer to restore the classic menu so the entry is visible
    # without clicking "Show more options".
    print("Windows 11 note")
    print("---------------")
    print("On Windows 11 the entry currently appears under 'Show more options'.")
    print("To show it directly in the top-level context menu, the classic")
    print("context menu can be restored system-wide (affects all apps).")
    print()
    answer = input("Enable classic context menu now? [Y/n]: ").strip().lower()
    if answer in ("", "y", "yes"):
        try:
            enable_classic_menu()
        except Exception as exc:
            print(f"Could not enable classic menu: {exc}")
    else:
        print("Skipped.  Run with --classic-menu later if you change your mind.")

    input("\nPress Enter to close...")


def uninstall_context_menu() -> None:
    """Remove the Windows Explorer context menu entry."""
    if not _is_admin():
        print("Administrator privileges are required.  Requesting elevation via UAC...")
        _relaunch_as_admin("--uninstall")
        return

    import winreg

    removed = 0
    for key in (r"*\shell\Resize1200\command", r"*\shell\Resize1200"):
        try:
            winreg.DeleteKey(winreg.HKEY_CLASSES_ROOT, key)
            removed += 1
        except FileNotFoundError:
            pass
        except Exception as exc:
            print(f"Could not remove {key}: {exc}")

    if removed:
        print("Context menu entry removed.")
    else:
        print("Context menu entry was not found (already removed?).")

    input("\nPress Enter to close...")


# ---------------------------------------------------------------------------
# Image resizing
# ---------------------------------------------------------------------------

def resize_image(path: Path, max_edge: int = 1200, overwrite: bool = False) -> None:
    """Resize a single image file.

    Args:
        path: path to the source image.
        max_edge: desired length of the longest side in pixels.
        overwrite: if True, replace the original; otherwise write a new file
            with ``_1200`` (or ``_<max_edge>``) inserted before the extension.
    """
    with Image.open(path) as img:
        w, h = img.size
        if w <= max_edge and h <= max_edge:
            print(f"{path}: already within {max_edge}px, skipping")
            return

        if w >= h:
            new_w = max_edge
            new_h = int(h * max_edge / w)
        else:
            new_h = max_edge
            new_w = int(w * max_edge / h)

        resized = img.resize((new_w, new_h), Image.LANCZOS)

        if overwrite:
            target = path
        else:
            suffix = f"_{max_edge}" if max_edge != 1200 else "_1200"
            target = path.with_name(f"{path.stem}{suffix}{path.suffix}")

        resized.save(target)
        print(f"{path} -> {target} ({new_w}x{new_h})")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import argparse

    # No arguments at all → the user double-clicked the exe; install the menu.
    if len(sys.argv) == 1:
        print("Resize1200 — context menu installer")
        print("====================================")
        install_context_menu()
        sys.exit(0)

    parser = argparse.ArgumentParser(
        description="Resize images so the longest edge is 1200px (or --max N)."
    )
    parser.add_argument(
        "files",
        nargs="*",
        type=Path,
        help="one or more image files to resize",
    )
    parser.add_argument(
        "--max",
        type=int,
        default=1200,
        help="length of the longest edge in pixels (default: 1200)",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="replace the original image instead of creating a new file",
    )
    parser.add_argument(
        "--install",
        action="store_true",
        help="register the Explorer context menu entry and exit",
    )
    parser.add_argument(
        "--uninstall",
        action="store_true",
        help="remove the Explorer context menu entry and exit",
    )
    parser.add_argument(
        "--classic-menu",
        action="store_true",
        help="(Windows 11) restore the classic context menu so the entry is always visible",
    )
    parser.add_argument(
        "--modern-menu",
        action="store_true",
        help="(Windows 11) revert to the modern context menu",
    )

    args = parser.parse_args()

    if args.install:
        install_context_menu()
        sys.exit(0)

    if args.uninstall:
        uninstall_context_menu()
        sys.exit(0)

    if args.classic_menu:
        try:
            enable_classic_menu()
        except Exception as exc:
            print(f"Failed: {exc}")
        input("\nPress Enter to close...")
        sys.exit(0)

    if args.modern_menu:
        try:
            disable_classic_menu()
        except Exception as exc:
            print(f"Failed: {exc}")
        input("\nPress Enter to close...")
        sys.exit(0)

    if not args.files:
        parser.print_help()
        sys.exit(1)

    for p in args.files:
        if not p.is_file():
            print(f"{p}: not a file, skipping")
            continue
        try:
            resize_image(p, max_edge=args.max, overwrite=args.overwrite)
        except Exception as exc:
            print(f"error processing {p}: {exc}")
