# Resize1200

Small utility to resize images so that their longest edge is 1200 pixels
while preserving the aspect ratio.  Distributed as a single standalone
executable — no Python installation required on the target machine.

## Building the executable

You need Python + pip on your **build** machine (not on the target machine).

```powershell
.\build.bat
```

This installs PyInstaller and Pillow, then produces `dist\resize1200.exe`.

## Installing the context menu entry

Double-click `resize1200.exe`.  It will request administrator privileges via
UAC and register a **"Resize to 1200px"** entry in the Windows Explorer
right-click context menu.

You can also install or remove it from the command line:

```bat
resize1200.exe --install
resize1200.exe --uninstall
```

> **Note:** Installation writes to `HKEY_CLASSES_ROOT\*\shell\Resize1200`
> which requires administrator rights.  The UAC prompt is triggered
> automatically.

## Windows 11 — context menu visibility

On Windows 11 the entry appears under **"Show more options"** by default.
To make it visible directly in the top-level context menu, the classic
context menu can be restored system-wide.

During installation you will be asked whether to enable this automatically.
You can also do it manually at any time:

```bat
resize1200.exe --classic-menu   # restore classic context menu
resize1200.exe --modern-menu    # revert to the Windows 11 modern menu
```

A sign-out/sign-in (or Explorer restart) is required for the change to
take effect.

### Manual revert via regedit

To restore the modern menu manually, delete this key in `regedit.exe`:

```
HKEY_CURRENT_USER\Software\Classes\CLSID\{86ca1aa0-34aa-4e8b-a509-50c905bae2a2}
```

## Command-line usage

```bat
resize1200.exe image.jpg              # creates image_1200.jpg
resize1200.exe *.png                  # process multiple files
resize1200.exe --overwrite foo.jpg    # replace the original file
resize1200.exe --max 800 bar.jpg      # use a different maximum edge
```

## Notes

* Images already within the target size are skipped (no upscaling).
* No format conversion — output is saved in the same format as the input.
* The output filename gets `_1200` (or `_<N>` when using `--max N`) inserted
  before the extension, e.g. `photo.jpg` → `photo_1200.jpg`.
* Errors on individual files are reported and do not abort the batch.
