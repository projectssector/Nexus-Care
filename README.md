# Nexus Care

A dark-mode eye-care app for Windows. Warm the screen colour and dim it, switch between day/night automatically, and take regular breaks. It runs quietly in the system tray.

![Nexus Care dashboard](assets/screenshot.png)

## Install (easiest)

1. Go to the [**Releases**](../../releases/latest) page and download `NexusCare-Setup-1.0.0.exe`.
2. Run it. No admin rights and no Python needed.
3. Leave **"Start Nexus Care when I sign in"** ticked so it is always running.

Windows SmartScreen may warn because the installer is not code-signed: click **More info > Run anyway**.

Uninstall from *Windows Settings > Apps > Nexus Care*.

## What it does

| Feature | Details |
|---|---|
| Colour temperature + brightness | Two sliders (1000K-7000K, 20-100%) applied live to the screen |
| Modes | Health, Game, Movie, Office, Editing, Reading, Custom, plus Pause (filter off). Each mode remembers its own day and night values; the reset arrow restores its defaults |
| Auto Day/Night | Switches between the day and night values by time (06:00 / 18:00) |
| Break reminders | Work timer with a full-screen "rest your eyes" screen and a Skip button |
| Always running | Close the window and it stays in the tray. Tray menu: Open, Pause filter, Exit |
| Start with Windows | Installer option, also in *Options* inside the app |
| One copy only | Launching it again just brings the running window forward |

Your settings are stored in `%APPDATA%\NexusCare\settings.json`.

## Known limits

- Windows only (uses the GDI gamma ramp). Some graphics drivers limit how dark/warm the ramp can go; Nexus Care then falls back to a milder setting.
- Focus, MagicX and fixed-time-only Auto Day/Night (no location lookup) are not built yet.
- The installer is unsigned (see above).

## Run from source

```powershell
pip install -r requirements.txt
python nexuscare.py
```

## Build the installer

Needs Python 3.10+ and [Inno Setup 6](https://jrsoftware.org/isdl.php) (`winget install JRSoftware.InnoSetup`).

```powershell
.\build.ps1        # creates dist\NexusCare-Setup-<version>.exe
```

## Layout

```
nexuscare.py          the app (Tk UI, gamma-ramp engine, tray, autostart)
nexus_icon.py         draws the icon (tray, window, exe)
installer/            Inno Setup script
build.ps1             one-command build
```

## License

MIT, see [LICENSE](LICENSE).
