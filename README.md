<p align="center"><img src="assets/hero.svg" alt="LidReach" width="680" /></p>

LidReach is an open-source utility for keeping a laptop accessible when its lid is closed. It started with a simple problem: my remote desktop stopped working after I closed my laptop, and I wanted to connect from my phone without a physical keyboard.

The current preview manages temporary power requests and helps you set up a private connection. You'll still need a remote desktop server and client. Closed-lid access has not been verified on physical hardware.

## Desktop preview

<p align="center"><img src="assets/desktop-preview.png" alt="LidReach on Linux: normal power mode, duration selection, Keep awake and Connection setup buttons" width="340" /></p>

1. Open LidReach and choose **Connection setup**. Set up your private network and remote desktop software.
2. Plug in your laptop and keep it on a ventilated surface.
3. Choose a duration and select **Keep awake**. Test access from another device before closing the lid.
4. Select **Stop** or close LidReach to release its temporary power request.

The interface uses Tk's Aqua theme on macOS, Windows themes where available and a compact Tk theme on Linux. The screenshot was captured from the Linux application. The macOS and Windows appearances still need testing on those platforms.

Download a preview from [Releases](../../releases) when available. Packages are not signed or notarized yet. Do not disable OS security protections to run them.

## Platform support

| Host | Power request | Closed-lid limitations |
| --- | --- | --- |
| Linux (systemd) | logind inhibitor | Desktop environment and display behavior vary. |
| macOS | `caffeinate` | Supported clamshell conditions still apply. |
| Windows | `SetThreadExecutionState` | Review the plugged-in lid action in Power Options; restore manual changes afterward. |

A power request cannot guarantee that your laptop remains accessible or provides a usable display. A powered-off computer cannot accept an ordinary remote desktop connection. Never place an awake laptop in a bag. Automatic battery and thermal monitoring are not implemented.

## Run from source

Python 3.10+ with Tk is required (`sudo apt install python3-tk` on Ubuntu).

```sh
python -m lidreach.gui
```

The command-line interface remains available:

```sh
python -m lidreach doctor
python -m lidreach hold --minutes 60 --confirm
```

Use `python3` or `py -3` if necessary. The CLI runs in the foreground until its duration expires or you press Ctrl+C. No persistent power settings are changed. `doctor --port 3389` checks a local TCP port only.

## Remote access

<img src="assets/connection.svg" alt="Phone or computer connecting through a private network to a laptop" width="760" />

Configure a trusted remote desktop server (such as GNOME Remote Desktop, Windows Remote Desktop on supported editions, or macOS Screen Sharing) and a compatible client. Keep remote desktop ports off the public internet; a private network such as Tailscale can carry the connection. The connection dialog checks the local Tailscale address, not the remote session itself.

## Roadmap

- Hardware compatibility testing with the lid closed.
- Guided setup, device pairing and system tray controls.
- Virtual display support and connection recovery.
- Mobile touch controls and on-screen keyboard.
- Battery and temperature safeguards.

Hardware reports and code contributions are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md). Remove credentials and personal information from logs before sharing them.

[MIT License](LICENSE)
