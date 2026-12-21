# OpenRive setup

## Install (Windows)

1. Download `win-x64-OpenRive-Setup.zip` from https://github.com/UpstandPlatform/OpenRive/releases (v0.2.14 was used) and check its SHA-256 against the digest GitHub lists for the asset.
2. Unzip it and run `OpenRive-Setup.exe`. The installer is not code-signed, so Windows SmartScreen may warn. It shows no confirmation when it finishes; the app lands in `%LOCALAPPDATA%\dev.openrive.app\stable\app` and no Start Menu shortcut is created.
3. Optional: create a Start Menu shortcut to `%LOCALAPPDATA%\dev.openrive.app\stable\app\bin\launcher.exe`, and set it as the handler for `.riv` files (registry `HKCU\Software\Classes\.riv` -> `OpenRive.riv`, with the open command `"launcher.exe" "%1"`).

## Launch OpenRive

- Start Menu: OpenRive, or run `%LOCALAPPDATA%\dev.openrive.app\stable\app\bin\launcher.exe`.
- PowerShell: `Start-Process "$env:LOCALAPPDATA\dev.openrive.app\stable\app\bin\launcher.exe"`
- Open a file: `launcher.exe path\to\file.riv`
- From source instead: `git clone https://github.com/UpstandPlatform/OpenRive.git`, then `bun install` and `bun run dev`, and open http://localhost:3000 (needs Bun 1.4+).

## MCP server

The desktop app serves MCP at `http://127.0.0.1:<port>/api/mcp` on loopback, with no key needed. The port is chosen each time the app starts, so a saved URL stops working after a restart (the client then reports ECONNREFUSED). Docs: https://github.com/UpstandPlatform/OpenRive/blob/main/docs/mcp.md

### Fix a broken MCP connection

1. Make sure OpenRive is running (see Launch above).
2. Find the port. List the listening ports of the OpenRive processes:

```powershell
$ids = (Get-CimInstance Win32_Process | ? { $_.ExecutablePath -like '*dev.openrive.app*' }).ProcessId
Get-NetTCPConnection -State Listen | ? { $ids -contains $_.OwningProcess } | Select LocalPort, OwningProcess
```

3. Probe each port. The right one answers with `serverInfo.name = openrive` (others return 400 or 403):

```powershell
Invoke-WebRequest "http://127.0.0.1:<port>/api/mcp" -Method Post -ContentType 'application/json' -Headers @{Accept='application/json, text/event-stream'} -Body '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"probe","version":"1"}}}'
```

4. Point the client at the new URL. For an Orca bot: `orca bot tools rm openrive`, then `orca bot tools add 'http://127.0.0.1:<port>/api/mcp' --name 'openrive'`. For Claude Code: `claude mcp add --transport http openrive http://127.0.0.1:<port>/api/mcp`.
5. Alternative that does not depend on the port: the stdio bridge from a source checkout, `bun apps/cli/src/index.ts mcp` (it starts its own server on http://localhost:3000 if none is running).
