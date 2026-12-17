# kuaitun

[English](README.md) | [简体中文](README.zh-CN.md)

A minimalist, zero-dependency CLI wrapper around **[Xray-core](https://github.com/XTLS/Xray-core)** (`VLESS + XTLS-Vision + REALITY`).

**Batteries included**: Multi-platform `Xray-core` binaries and shared smart-routing databases (`geoip.dat`, `geosite.dat`) are already bundled inside `core/`. No extra downloads, no hand-written JSON files, no domain name, and no SSL certificate required.

Deploy on your Ubuntu VM with **one command**, and connect from your computer with **two letters (`kt`)**.

---

## What's Inside

- **Bundled Xray-core (`core/`)**: Ready offline for `Linux (x86_64 / ARM64)`, `Windows (x64)`, and `macOS (Apple Silicon / Intel)`, sharing a single copy of `geoip.dat` and `geosite.dat`.
- **Zero Python Dependencies**: Powered solely by the Python 3.9+ standard library.
- **One-Command Server Setup**: Automatically generates keys, enables Linux TCP BBR, installs a `systemd` auto-start service, and outputs a standard `vless://...` URI.
- **Two-Letter Daily Connection**: Type `kt` to connect with smart routing (LAN & CN direct, everything else tunneled) and automatic Windows/macOS system proxy setup; press `Ctrl+C` to disconnect and cleanly restore your OS settings.

---

## Before You Start

You only need two things:

1. **An Ubuntu / Debian VM (VPS)** with a public IP address and `sudo` access (e.g., Google Cloud, AWS, Vultr, DigitalOcean, etc.).
   - Ubuntu comes with Python 3 pre-installed—nothing extra to install on the server.
2. **Your personal computer** (Windows 10/11, macOS, or Linux) with **Git** and **Python 3.9+** installed.
   - Check in PowerShell / Terminal: `python --version` (or `python3 --version`).
   - **Windows beginners**: Download Python from [python.org](https://www.python.org/downloads/) and make sure to check **"Add python.exe to PATH"** at the bottom of the installer before clicking Install.

---

## Part 1: Set Up Your Ubuntu Server (Takes ~2 Minutes)

Suppose you just created a fresh Ubuntu VM. Follow these 4 steps in order:

### Step 1: Open Port `443` in Your Cloud Firewall

`kuaitun` listens on **TCP port `443`** by default. Open inbound `TCP 443` in your cloud provider's web console first:

- **Google Cloud (GCP)**: `VPC network` → `Firewall` → `Create firewall rule` → Direction: `Ingress`, Targets: `All instances in the network` (or your tag), Source IPv4 ranges: `0.0.0.0/0`, Protocols and ports: check `TCP` and enter `443` → `Create`.
- **AWS EC2**: `Security Groups` → `Inbound rules` → `Add rule` → Type: `HTTPS` (Port `443`), Source: `Anywhere-IPv4 (0.0.0.0/0)` → `Save`.
- **Vultr / DigitalOcean / Others**: Allow inbound `TCP 443` in the firewall / security group panel.
- **If you enabled Ubuntu's local firewall (`ufw`)**: Also run `sudo ufw allow 443/tcp` inside the Ubuntu terminal.

> **Port 443 already in use?** (e.g., by Nginx or Caddy) Just open another port like `8443` in the firewall, and add `--port 8443` in Step 3 below.

### Step 2: Open Your Ubuntu VM Terminal Directly (No Local SSH Setup Needed!)

You do **not** need to configure local SSH keys or remote SSH development tools. Just open the built-in browser terminal directly from your cloud provider's dashboard:

- **Google Cloud (GCP)**: Go to `Compute Engine` → `VM instances` → click the **`SSH`** button next to your Ubuntu VM to open the browser terminal.
- **AWS EC2**: Select your instance → click **`Connect`** → choose **`EC2 Instance Connect`** → **`Connect`**.
- **Vultr / DigitalOcean / Linode**: Click the **`Console`** or **`Launch Console`** button on your VM page.
- *(Optional)* If you already have local SSH configured, you can of course connect via `ssh <username>@<SERVER_IP>`.

### Step 3: Clone & Start the Server Inside Ubuntu

Paste and run these 4 commands directly inside your Ubuntu VM terminal:

```bash
git clone https://github.com/GallantTarry/kuaitun.git
cd kuaitun
bash install.sh
sudo kt serve --daemon
```

*(If `git` is not installed on a minimal Ubuntu image, install it first with `sudo apt update && sudo apt install -y git`.)*

What `sudo kt serve --daemon` does automatically:
1. Picks the bundled `core/linux-amd64/xray` (or `linux-arm64`) binary directly—no extra download needed.
2. Enables Linux **TCP BBR** congestion control for faster cross-border speeds.
3. Generates your private `UUID`, `X25519` key pair, and `shortId` (saved under `/root/.kuaitun/state/`).
4. Registers and starts `kuaitun.service` in `systemd` so it runs 24/7 in the background and auto-starts after reboots.
5. Prints a share link starting with **`vless://...`**.

### Step 4: Copy Your Connection Link

Look at the terminal output and **copy the entire `vless://...` line**:

```text
vless://xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx@YOUR_SERVER_IP:443?encryption=none&flow=xtls-rprx-vision&security=reality&...#kuaitun
```

> **Keep this link secret.** Anyone who has it can route traffic through your server.  
> You can now close the Ubuntu browser terminal—the server stays running in the background. (Need the link again later? Run `sudo kt uri` on the server.)

---

## Part 2: Connect From Your Local Computer

Back on your own Windows / macOS / Linux computer:

### Step 1: Install `kuaitun`

Open **PowerShell** (Windows) or **Terminal** (macOS / Linux) and run:

```bash
git clone https://github.com/GallantTarry/kuaitun.git
cd kuaitun
pip install .
```

*(If `pip` is not found on macOS/Linux, use `pip3 install .` or `python3 -m pip install .`.)*

Verify that the bundled kernel and smart-routing database are detected:

```bash
kt status
```

You should see a line ending with **`(geo assets ready)`**, for example:

```text
[kuaitun] Version  : v1.0.0
[kuaitun] Data Dir : C:\Users\YourName\.kuaitun
[kuaitun] Xray Bin : ...\core\windows-amd64\xray.exe (geo assets ready)
```

### Step 2: First-Time Connection (Paste the Link Once)

Paste the `vless://...` link from Part 1 inside **double quotes**:

```bash
kt "vless://your-uuid@your-server-ip:443?..."
```

> **Important**: Always wrap the link in `"double quotes"`! The link contains `&` symbols that PowerShell and Bash will misinterpret without quotes.

`kuaitun` saves your server profile locally and connects immediately.

### Step 3: Everyday Usage

From now on, you never need the long link again. Just open any terminal and type:

```bash
kt
```

Available modes:
- **`kt`** *(Recommended default)*: **Smart Routing + Auto System Proxy**. Local network and mainland China sites/IPs connect directly at full speed; all other traffic goes through your server.
- **`kt -g`**: **Global Proxy Mode**. Routes **all** traffic through your server (useful for testing your server IP or accessing uncategorized sites).
- **`kt --no-proxy`**: Starts local `SOCKS5 (127.0.0.1:10808)` and `HTTP (127.0.0.1:10809)` ports only without modifying OS system proxy settings.

### Step 4: Verify & Disconnect Safely

- **Verify**: Keep the `kt` terminal open, open a second terminal, and run:
  ```bash
  curl -x http://127.0.0.1:10809 https://ip.sb
  ```
  If it prints your **Ubuntu server's IP address**, everything is working.
- **Disconnect**: Press **`Ctrl + C`** in the `kt` window. `kuaitun` stops the tunnel and **automatically restores** your Windows/macOS system proxy.

---

## Part 3: Use the Same Server on Your Phone (Optional)

Because `kuaitun` uses standard `VLESS + Vision + REALITY`, the exact same `vless://...` link works out of the box in popular mobile and GUI apps:

- **iOS**: Shadowrocket, Stash, Streisand, FoXray
- **Android**: v2rayNG, Nekobox, Hiddify
- **Desktop GUI**: v2rayN, Clash Verge Rev / Mihomo Party

Just copy the URI (`sudo kt uri` on the server) and import from clipboard.

---

## Upgrading (If You Already Installed an Older Version)

### Upgrade on Your Ubuntu Server

If you previously cloned `kuaitun` and want to update cleanly (this avoids `git pull` merge conflicts while keeping your existing credentials intact):

```bash
cd ~/kuaitun
git fetch --all && git reset --hard origin/main
bash install.sh
sudo kt serve --daemon
```

### Upgrade on Your Local Computer

Enter your local `kuaitun` folder and reinstall:

```bash
cd kuaitun
git fetch --all && git reset --hard origin/main
pip install --upgrade .
```

---

## Complete Uninstall Guide

### Uninstall on Ubuntu Server

Run these commands in your Ubuntu VM terminal to completely stop the service, remove global commands, and wipe all files:

```bash
# 1. Stop and remove the systemd background service
sudo systemctl disable --now kuaitun
sudo rm -f /etc/systemd/system/kuaitun.service
sudo systemctl daemon-reload

# 2. Remove global commands
sudo rm -f /usr/local/bin/kuaitun /usr/local/bin/kt

# 3. Remove saved credentials, configs, and the cloned folder
sudo rm -rf /root/.kuaitun
rm -rf ~/.kuaitun ~/kuaitun
```

### Uninstall on Local Computer

1. Make sure `kt` is stopped cleanly with **`Ctrl + C`** (so your OS system proxy is already restored).
2. Remove the CLI package:
   ```bash
   pip uninstall -y kuaitun
   ```
3. Delete saved local profiles and the cloned folder:
   - **Windows (PowerShell)**:
     ```powershell
     Remove-Item -Recurse -Force "$HOME\.kuaitun"
     ```
     *(Then delete your cloned `kuaitun` folder manually.)*
   - **macOS / Linux**:
     ```bash
     rm -rf ~/.kuaitun
     ```
     *(Then delete your cloned `kuaitun` folder.)*

---

## Command Reference

### Local Computer (Client)

| Command | Description |
| :--- | :--- |
| `kt "vless://..."` | Save a server URI and connect immediately (also used to switch servers) |
| `kt` | Connect using saved profile (Smart Routing + Auto System Proxy) |
| `kt -g` | Connect in Global Proxy mode (route all traffic via server) |
| `kt --no-proxy` | Expose local SOCKS5 (`10808`) & HTTP (`10809`) without changing OS proxy |
| `kt --socks-port 1080 --http-port 1081` | Use custom local proxy ports |
| `kt --xray-path /path/to/xray` | Override the bundled `Xray-core` with a custom binary |
| `kt status` | Check version, bundled kernel path, geo assets, and saved profile |

### Ubuntu Server (Server)

> Because the server is deployed with `sudo`, also run management commands with `sudo` so they read the same `/root/.kuaitun` state directory.

| Command | Description |
| :--- | :--- |
| `sudo kt serve --daemon` | Initialize credentials, enable BBR, and start `systemd` service |
| `sudo kt serve --daemon --port 8443` | Use a custom TCP port instead of `443` |
| `sudo kt serve --daemon --sni www.apple.com` | Customize the REALITY camouflage target domain (default: `www.microsoft.com`) |
| `sudo kt serve --daemon --reset` | Regenerate UUID, X25519 keys, and shortId (invalidates previous links) |
| `sudo kt uri` | Reprint the `vless://...` share URI |
| `sudo kt status` | Check `systemd` service status and active server configuration |
| `sudo kt stop` | Stop the background `systemd` service |

---

## Troubleshooting (FAQ)

**1. `kt` is not recognized after `pip install .` on Windows.**
Python's `Scripts` folder is not in your Windows `PATH`. Re-run the Python installer → click **Modify** → enable **"Add Python to environment variables"**, then open a new terminal. You can also run `python -m kuaitun` as a fallback.

**2. I closed the terminal using the `×` button instead of `Ctrl+C`, and now websites won't load!**
Force-closing skipped proxy cleanup. Fix it in 3 seconds:
- **Fastest way**: Run `kt` again, wait 1 second, then press **`Ctrl + C`** properly.
- **Manual (Windows)**: `Settings` → `Network & internet` → `Proxy` → `Manual proxy setup` → `Edit` → turn **Off** `Use a proxy server`.
- **Manual (macOS)**: `System Settings` → `Network` → `Wi-Fi` → `Details` → `Proxies` → turn off **Web Proxy (HTTP)** and **Secure Web Proxy (HTTPS)**.

**3. Terminal shows `Connected`, but web pages time out.**
Almost always caused by port `443` (or your custom `--port`) being blocked by the cloud firewall. Re-check **Part 1, Step 1**, and run `sudo kt status` on your Ubuntu server to make sure `kuaitun.service` says `(active)`.

**4. Browser works, but CLI tools (`git`, `curl`, `npm`) don't use the tunnel.**
OS system proxy covers browsers and most desktop apps, while terminal commands often require proxy environment variables:
- **Windows PowerShell**: `$env:HTTP_PROXY="http://127.0.0.1:10809"; $env:HTTPS_PROXY="http://127.0.0.1:10809"`
- **macOS / Linux**: `export http_proxy=http://127.0.0.1:10809 https_proxy=http://127.0.0.1:10809`

**5. `git clone` says `destination path 'kuaitun' already exists` on Ubuntu.**
You already downloaded an older copy before. Follow the **Upgrading** section above (`git fetch --all && git reset --hard origin/main`) to overwrite it cleanly, or uninstall it first.

**6. `Permission denied` when running `install.sh` or `xray` on Ubuntu.**
Run `bash install.sh` instead of `./install.sh`. `kuaitun` automatically adds execute permission (`chmod +x`) to the bundled `xray` binary on startup.

---

## Credits & License

- Powered by [XTLS/Xray-core](https://github.com/XTLS/Xray-core) (MPL-2.0)
- Distributed under the [MIT License](LICENSE)