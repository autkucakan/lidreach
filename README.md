<p align="center">
  <img src="assets/hero.svg" alt="LidReach: Close your laptop. Stay connected. Project in early development." width="100%" />
</p>

<p align="center">
  <a href="#what-were-building">Features</a> · <a href="#platforms">Platforms</a> · <a href="#roadmap">Roadmap</a> · <a href="CONTRIBUTING.md">Contribute</a>
</p>

<p align="center">
  <img alt="MIT license" src="https://img.shields.io/badge/license-MIT-168575?style=flat-square" />
  <img alt="Development status: early development" src="https://img.shields.io/badge/status-early%20development-64748b?style=flat-square" />
  <img alt="Target hosts: Linux, macOS and Windows" src="https://img.shields.io/badge/target%20hosts-Linux%20%7C%20macOS%20%7C%20Windows-168575?style=flat-square" />
</p>

## Why LidReach?

I wanted to leave my laptop on a desk with the lid closed and use it from my phone. My original setup used Sunshine, Moonlight and Tailscale. Keeping the machine awake worked for a while, but remote access eventually failed. I also wanted a desktop I could use comfortably without a physical keyboard.

LidReach is an open-source project for that use case. The aim is to make a closed laptop available remotely without manually adjusting sleep settings or leaving its built-in screen on.

The first prototype provides temporary power requests and local diagnostics. It works alongside an existing remote desktop server; it does not contain a screen-streaming server or mobile client. Closed-lid compatibility has not been verified on hardware yet.

## What we're building

<table>
<tr><td width="76"><img src="assets/icon-lid.svg" width="56" alt="Closed laptop" /></td><td><strong>Closed-lid access</strong><br />Keep a laptop reachable with its lid closed, subject to the hardware and operating system's power and cooling limits.</td></tr>
<tr><td><img src="assets/icon-touch.svg" width="56" alt="Touch controls" /></td><td><strong>Use it from your phone</strong><br />Touch navigation, an on-screen keyboard and a desktop that remains usable on a small screen.</td></tr>
<tr><td><img src="assets/icon-network.svg" width="56" alt="Private network" /></td><td><strong>Private connections</strong><br />Support private networking and authenticated remote access without requiring a public remote desktop port.</td></tr>
<tr><td><img src="assets/icon-power.svg" width="56" alt="Power management" /></td><td><strong>Power management you control</strong><br />An explicit remote-access mode, battery and thermal safeguards, and a return to normal sleep settings when you turn it off.</td></tr>
</table>

## How it should work

<img src="assets/connection.svg" alt="Planned connection flow from a phone or computer through a private connection to a closed laptop" width="100%" />

The host must remain powered on. If it loses its physical display when the lid closes, LidReach will need a supported virtual display or remote session. The exact mechanism will depend on the platform. We also want to preserve the user's existing desktop and running applications wherever the OS permits it.

LidReach is not intended to bypass authentication, firmware protections or hardware safety limits. A powered-off computer cannot accept a normal remote desktop connection.

## Try the prototype

Python 3.10 or newer is required. From the repository root:

```sh
python -m lidreach doctor
python -m lidreach hold --minutes 60 --confirm
```

On Linux or macOS, use `python3` if `python` is unavailable. On Windows, use `py -3` if needed. You can also install the CLI locally in a virtual environment with `python -m pip install .` and run `lidreach doctor`.

Connect the laptop to AC power and keep it on a ventilated surface. The command runs in the foreground and stops after the requested time or Ctrl+C. It does not edit persistent power settings. Do not put an awake, closed laptop in a bag. Battery and thermal monitoring are planned; the confirmation flag does not check them automatically.

For remote access, configure a trusted desktop server and client separately (for example, GNOME Remote Desktop on Linux, Windows Remote Desktop on supported editions, or macOS Screen Sharing). Connect through a private network such as Tailscale. Use a mobile client with touch controls and a software keyboard. Do not expose remote desktop ports directly to the public internet. `doctor --port 3389` checks loopback TCP only; it cannot verify an authenticated remote session.

## Platforms

| Host | Prototype implementation | Closed-lid access |
| :--- | :--- | :--- |
| Linux (systemd) | Temporary logind lid, sleep and idle inhibitors | Requires real hardware and desktop-session testing |
| macOS | Temporary `caffeinate -is` assertion | Requires supported clamshell conditions; no guarantee without external display |
| Windows | Native `SetThreadExecutionState` idle-sleep request | Set plugged-in lid action to Do nothing in Power Options; restore it manually afterward |
| Android / iOS | External remote desktop clients | Native LidReach client planned |

On Linux, a desktop environment may implement its own lid handling. On macOS, a power assertion does not override all lid sleep policies. Windows' native idle-sleep request does not override the lid action. No platform is yet certified for closed-lid remote access. A display server may still stop providing a usable image even when the machine stays awake.

## Roadmap

- Verify real closed-lid sessions across Linux, Windows and macOS, with and without an external display where supported.
- Add connection diagnostics, virtual display integration and session recovery.
- Add an optional graphical controller and mobile-friendly access.
- Add hardware-aware power and cooling safeguards and publish compatibility results.

## Getting involved

There is no production release or graphical installer yet. If you have experienced remote access failures after closing your laptop, a report with your OS version, hardware, remote desktop software and power configuration would help. Please remove credentials and personal information from logs before sharing them.

See the [contribution guide](CONTRIBUTING.md) and [security policy](SECURITY.md).

## License and funding

LidReach is licensed under the [MIT License](LICENSE). Donations and sponsorship may help cover testing hardware and maintenance costs.
