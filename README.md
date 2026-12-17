# kuaitun

[English](README.md) | [简体中文](README.zh-CN.md)

A minimalist, zero-dependency CLI wrapper around **[Xray-core](https://github.com/XTLS/Xray-core)** (`VLESS + XTLS-Vision + REALITY`).

Deploy a private tunnel on your Linux server with **one command**, and connect from your computer with **two letters (`kt`)**. No hand-written JSON files, no domain name, and no SSL certificate required.

---

## What Does This Tool Do?

Setting up a modern encrypted tunnel usually requires manually downloading `Xray-core`, generating encryption keys, writing complex JSON files, configuring `systemd`, and manually toggling your computer's proxy settings every time.

`kuaitun` automates the entire lifecycle for both ends:

- **On your server (Ubuntu / Debian)**: Downloads `Xray-core`, generates random keys, enables Linux TCP BBR for better speed, runs it permanently in the background, and gives you a single `vless://...` connection link.
- **On your computer (Windows / macOS / Linux)**: Saves that link once, starts a local tunnel whenever you type `kt`, automatically enables your OS system proxy + smart routing (local/CN traffic goes direct), and cleanly restores everything when you press `Ctrl+C`.

---

## Prerequisites

Before you start, make sure you have:

1. **A Linux server (VPS)** running Ubuntu 20.04+ or Debian 11+ with a public IP address and `sudo` access (for example: Google Cloud, AWS, Vultr, DigitalOcean, etc.).
2. **Your personal computer** (Windows 10/11, macOS, or Linux) with **Python 3.9 or newer** installed.
   - To check if Python is installed, open Terminal / PowerShell and run `python --version` (or `python3 --version`).
   - **Windows beginners**: Download Python from [python.org](https://www.python.org/downloads/) and make sure to check **"Add python.exe to PATH"** at the bottom of the installer!

---

## Step-by-Step Setup Guide

### Step 1: Open Port `443` in Your Cloud Firewall

Your server will listen on **TCP port `443`** by default. Before running anything, allow incoming traffic to `TCP 443` in your cloud provider's web console:

- **Google Cloud (GCP)**: VPC network → Firewall → Create firewall rule → Direction: `Ingress`, Targets: `All instances` (or your tag), Source IPv4 ranges: `0.0.0.0/0`, Protocols and ports: `TCP 443`.
- **AWS EC2**: Security Groups → Inbound rules → Add rule → Type: `HTTPS` (TCP `443`), Source: `Anywhere-IPv4 (0.0.0.0/0)`.
- **Vultr / DigitalOcean / Others**: Ensure TCP `443` is not blocked by their cloud firewall.
- **Ubuntu local firewall (only if you enabled UFW)**: Run `sudo ufw allow 443/tcp` on the server.

> **Tip**: If port `443` is already used by Nginx or another web server on your VPS, you can pick any other port (e.g., `8443`)—just open that port in the firewall and pass `--port 8443` in Step 2.

---

### Step 2: Set Up Your Linux Server

Log into your Linux server via SSH, then run these 4 commands:

```bash
git clone https://github.com/GallantTarry/kuaitun.git
cd kuaitun
./install.sh
sudo kt serve --daemon
```

What happens automatically:
1. Installs the global `kuaitun` and `kt` commands (no `pip` required).
2. Downloads the official `Xray-core` binary for your server's CPU architecture.
3. Enables Linux BBR congestion control.
4. Generates your private `UUID`, `X25519` key pair, and `shortId`.
5. Registers and starts a `systemd` background service (`kuaitun.service`) that auto-starts on reboot.
6. Prints your **Share URI** starting with `vless://...`.

**Copy the entire `vless://...` line**—you will need it in Step 4.

> **Keep this link private!** Anyone with this URI can route traffic through your server.

---

### Step 3: Install on Your Local Computer

Open **PowerShell / Command Prompt** (Windows) or **Terminal** (macOS / Linux):

```bash
git clone https://github.com/GallantTarry/kuaitun.git
cd kuaitun
pip install .
```

*(If `pip` is not found on macOS/Linux, try `pip3 install .` or `python3 -m pip install .`.)*

Verify that installation succeeded:

```bash
kt --version
```

#### Optional: Manual / Offline `Xray-core` Setup (If GitHub Is Slow or Blocked)

When you run `kt` for the first time, it tries to download `Xray-core` from GitHub automatically. If your local network cannot reach GitHub directly, simply place `Xray-core` locally once:

1. Download the matching zip from [XTLS/Xray-core Releases](https://github.com/XTLS/Xray-core/releases):
   - Windows 64-bit: `Xray-windows-64.zip`
   - macOS Apple Silicon (M1/M2/M3/M4): `Xray-macos-arm64-v8a.zip`
   - macOS Intel: `Xray-macos-64.zip`
   - Linux 64-bit: `Xray-linux-64.zip`
2. Extract **`xray.exe`** (or **`xray`**), **`geoip.dat`**, and **`geosite.dat`** into this folder (create it if it doesn't exist):
   - **Windows**: `C:\Users\<YourUsername>\.kuaitun\bin\`
   - **macOS / Linux**: `~/.kuaitun/bin/`
   - *(Alternatively, put them in `./.bin/` inside the cloned `kuaitun` folder.)*
3. Check that `kuaitun` detects it:

```bash
kt status
```

You should see `Xray Bin : ... (geo assets ready)`.

---

### Step 4: Connect and Daily Usage

#### First-Time Connection (Only Once)

Paste the `vless://...` URI you copied from your server inside **double quotes**:

```bash
kt "vless://your-uuid@your-server-ip:443?..."
```

> **Important**: Always wrap the URI in `"double quotes"`! The link contains `&` characters that shells like PowerShell and Bash will misinterpret without quotes.

`kuaitun` automatically saves your server profile locally and connects immediately.

#### Everyday Usage

From now on, you never need to paste the link again. Just open a terminal and type:

```bash
kt
```

- **Default mode (`kt`)**: Smart Routing + Auto System Proxy. Private LAN addresses and mainland China websites/IPs connect directly at full local speed; everything else goes through your server.
- **Global mode (`kt -g`)**: Sends **all** traffic through your server (useful when testing your server IP or accessing sites not matched by rules).
- **Local ports only (`kt --no-proxy`)**: Starts local `SOCKS5 (127.0.0.1:10808)` and `HTTP (127.0.0.1:10809)` proxies without touching your OS proxy settings.

#### Verify It Works

Keep the `kt` window open, open a second terminal, and run:

```bash
curl -x http://127.0.0.1:10809 https://ip.sb
```

If it prints your **server's IP address**, the tunnel is working.

#### Disconnect Safely

Press **`Ctrl + C`** in the `kt` terminal window.

`kuaitun` will stop the tunnel and **automatically restore your Windows or macOS system proxy** to its previous state.

---

### Step 5: Use the Same Server on Your Phone (Optional)

Because `kuaitun` uses the standard `VLESS + Vision + REALITY` protocol, your exact same `vless://...` URI works directly in popular mobile and desktop apps:

- **iOS**: Shadowrocket, Stash, Streisand, FoXray
- **Android**: v2rayNG, Nekobox, Hiddify
- **Desktop GUI**: v2rayN, Clash Verge Rev / Mihomo Party

Just copy the URI (run `sudo kt uri` on your server anytime to display it again) and import it from clipboard.

---

## Command Reference

### Client Commands (Local Computer)

| Command | Description |
| :--- | :--- |
| `kt "vless://..."` | Save a server URI and connect immediately |
| `kt` | Connect using saved profile (Smart Routing + OS System Proxy) |
| `kt -g` | Connect in Global Proxy mode (all traffic via server) |
| `kt --no-proxy` | Expose local SOCKS5 (`10808`) & HTTP (`10809`) without touching OS proxy |
| `kt --socks-port 1080 --http-port 1081` | Use custom local proxy ports |
| `kt --xray-path /path/to/xray` | Specify a custom `Xray-core` binary path |
| `kt status` | Inspect version, Xray binary, geo assets, and saved profile |

### Server Commands (Linux VPS)

> If you deployed the server with `sudo`, also run server management commands with `sudo` so they read the same `/root/.kuaitun` state directory.

| Command | Description |
| :--- | :--- |
| `sudo kt serve --daemon` | Initialize credentials, enable BBR, and start `systemd` service |
| `sudo kt serve --daemon --port 8443` | Deploy on a custom TCP port instead of `443` |
| `sudo kt serve --daemon --sni www.apple.com` | Customize the REALITY camouflage target domain |
| `sudo kt serve --daemon --reset` | Regenerate UUID, X25519 keys, and shortId (invalidates old links) |
| `sudo kt uri` | Reprint the server share URI |
| `sudo kt status` | Check `systemd` service status and active server info |
| `sudo kt stop` | Stop the background `systemd` service |

---

## Troubleshooting (FAQ)

**1. `kt` is not recognized after running `pip install .` on Windows.**
Your Python `Scripts` directory is not in the Windows `PATH`. Re-run the Python installer, click **Modify**, and enable **"Add Python to environment variables"**, then open a new terminal. Alternatively, run `python -m kuaitun` directly.

**2. I closed the terminal window with the X button instead of `Ctrl+C`, and now websites won't load!**
Closing the window abruptly prevented `kuaitun` from restoring your system proxy. Fix it in 3 seconds:
- **Fastest way**: Run `kt` again, wait 1 second, then press **`Ctrl + C`** properly.
- **Manual way (Windows)**: Open **Settings → Network & internet → Proxy → Manual proxy setup → Edit** and toggle **Use a proxy server** to **Off**.
- **Manual way (macOS)**: Open **System Settings → Network → Wi-Fi → Details → Proxies** and turn off **Web Proxy (HTTP)** and **Secure Web Proxy (HTTPS)**.

**3. It says `Connected`, but web pages time out.**
90% of the time, TCP port `443` (or your custom `--port`) is blocked by your cloud provider's firewall. Double-check **Step 1**, and run `sudo kt status` on your server to confirm `kuaitun.service` says `(active)`.

**4. Terminal commands like `git`, `curl`, or `npm` don't go through the tunnel.**
Windows/macOS system proxy automatically covers browsers and most desktop apps, while CLI tools often require explicit proxy environment variables:
- **PowerShell**: `$env:HTTP_PROXY="http://127.0.0.1:10809"; $env:HTTPS_PROXY="http://127.0.0.1:10809"`
- **Bash / Zsh**: `export http_proxy=http://127.0.0.1:10809 https_proxy=http://127.0.0.1:10809`

**5. Why did it fall back to Global Proxy mode?**
Smart routing requires `geoip.dat` and `geosite.dat` to sit in the same folder as your `xray` binary. Make sure you extracted the entire official `Xray-core` zip rather than just the single executable.

---

## Credits & License

- Powered by [XTLS/Xray-core](https://github.com/XTLS/Xray-core) (MPL-2.0)
- Distributed under the [MIT License](LICENSE)