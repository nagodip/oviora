# Oviora

Oviora is a small family of developer tools by **Nagodip**. This repository is the home page: it holds no code, only the map to everything else.

## The tools

| Tool | What it is | Status | Source | Downloads |
| --- | --- | --- | --- | --- |
| **Oviora Builder** | Command-line tool | Available | [OvioraBuilder](https://github.com/nagodip/OvioraBuilder) | [Releases](https://github.com/nagodip/OvioraBuilder/releases) |
| **Oviora Studio** | Desktop editor | v0.1.0 | [Oviora-Studio](https://github.com/nagodip/Oviora-Studio) | [Releases](https://github.com/nagodip/Oviora-Studio/releases) |
| **AI Terminal Bridge** | Connects an AI chat in your browser to PowerShell on Windows | Early preview | [ai-terminal-bridge](https://github.com/nagodip/ai-terminal-bridge) | [Releases](https://github.com/nagodip/ai-terminal-bridge/releases) |

## Quick links

- npm package: [oviora-builder](https://www.npmjs.com/package/oviora-builder)
- YouTube: [@OvioraBuilder](https://www.youtube.com/@OvioraBuilder)

## Repository map

```
github.com/nagodip/
├── oviora              ← you are here (index and documentation)
├── OvioraBuilder       ← Oviora Builder (CLI)
├── Oviora-Studio       ← Oviora Studio (desktop editor)
└── ai-terminal-bridge  ← AI Terminal Bridge (early preview)
```

## Documentation

### Oviora Builder

Install from npm:

```
npm install -g oviora-builder
```

Installers and release notes are on the [Builder Releases page](https://github.com/nagodip/OvioraBuilder/releases).

### Oviora Studio

Download the Windows installer from the [Studio Releases page](https://github.com/nagodip/Oviora-Studio/releases) and run it.

### AI Terminal Bridge

AI Terminal Bridge lets a Claude chat in your browser write PowerShell scripts, runs them after a safety check, and sends the real output back to the chat.

**Requirements:** Windows 10 or 11, Brave browser, a Claude.ai account.

**Install:**

1. Download `AI-Terminal-Bridge-Setup.exe` from the [Bridge Releases page](https://github.com/nagodip/ai-terminal-bridge/releases).
2. Run it. No admin rights are needed. The app is unsigned, so Windows SmartScreen may show a warning.
3. Follow the extension setup wizard on the last screen.
4. Open a new PowerShell window and run `bridge`.

**Read before using:** the Bridge runs AI-written code with your user permissions. It is not a sandbox, and its risk scanner is pattern-based and can be bypassed. Use it on files you can afford to lose. Full details are in the [Bridge README](https://github.com/nagodip/ai-terminal-bridge#readme).

## Getting help

Open an issue in the repository of the tool you are using.

---

Made by **Oviora** · Author: Nagodip
This is an independent project and is not affiliated with or endorsed by Anthropic.
