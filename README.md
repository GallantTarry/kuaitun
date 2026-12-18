# kuaitun

English | [简体中文](./README.zh-CN.md)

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
git clone [https://github.com/GallantTarry/kuaitun.git](https://github.com/GallantTarry/kuaitun.git)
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
git clone [https://github.com/GallantTarry/kuaitun.git](https://github.com/GallantTarry/kuaitun.git)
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
  curl -x [http://127.0.0.1:10809](http://127.0.0.1:10809) [https://ip.sb](https://ip.sb)
  ```
  If it prints your **Ubuntu server's IP address**, everything is working.
- **Disconnect**: Press **`Ctrl + C`** in the `kt` window. `kuaitun` stops the tunnel and **automatically restores** your Windows/macOS system proxy.

---

## Part 3: Use on Mobile (Shadowrocket) & Desktop GUI Clients (Clash Verge Rev, etc.)

Because `kuaitun` uses standard `VLESS + XTLS-Vision + REALITY`, the exact same `vless://...` URI (print it anytime via `sudo kt uri` on the server) works across popular mobile and desktop GUI clients:

- **iOS**: Shadowrocket, Stash, Streisand, FoXray
- **Android**: v2rayNG, Nekobox, Hiddify
- **Desktop GUI**: v2rayN (simplest option—just copy the URI and press `Ctrl + V`), Clash Verge Rev / Mihomo Party / FlClash

> **Note**: Do **not** run CLI `kt` and Clash Verge / v2rayN system proxy at the same time on the same machine, or they will overwrite each other's OS proxy settings.

---

### 1. Import into iOS Shadowrocket

Shadowrocket supports `VLESS + Vision + REALITY` out of the box:

1. **Copy the URI**: Run `sudo kt uri` on your Ubuntu server, copy the full `vless://...` URI, and send it securely to your iPhone (delete chat logs afterward so it is not exposed).
2. **One-tap import**: Open Shadowrocket with the URI in your clipboard. It usually prompts to add the node automatically; if not, tap **`+`** in the top-right corner and import from clipboard.
3. **Verify key fields** (normally parsed automatically; tap **`ⓘ`** next to the node if it fails to connect):
    - **Type**: `VLESS`
    - **Address / Port / UUID**: matches your server output (default port `443`)
    - **Flow**: `xtls-rprx-vision`
    - **TLS / Reality**: enabled, with `SNI` (default `www.microsoft.com`), `Public Key`, `Short ID`, and `uTLS` (`chrome`) matching your URI
4. **Routing mode & test**:
    - Run **Connectivity Test** on the home screen to verify latency;
    - Set **Global Routing** to **Config** for smart routing (direct for CN/LAN, proxied for others), or temporarily switch to **Proxy** to test end-to-end connectivity.

---

### 2. Import into Clash Verge Rev / Mihomo Party (Complete YAML Guide)

> **Core requirement (important)**: **Legacy Clash / Clash for Windows (discontinued) cannot parse `VLESS + REALITY`** and will fail on import. You must use a client powered by the **Mihomo (formerly Clash Meta)** core—such as **Clash Verge Rev**, **Mihomo Party**, or **FlClash**—with an up-to-date Mihomo core (`v1.19.33+` recommended).

Clash-based clients do not accept a raw `vless://` link in the remote subscription URL field; convert it into a local `.yaml` profile instead.

#### Step 1: Map your `vless://` URI parameters into YAML

Extract these 6 values from your `sudo kt uri` output:

| Field in `vless://` URI | Field in YAML | Description |
| :--- | :--- | :--- |
| `vless://<UUID>@...` | `uuid` | Your server UUID |
| `@<SERVER_IP>:<PORT>` | `server` / `port` | Server public IP and port (default `443`) |
| `sni=...` | `servername` | REALITY camouflage domain (default `www.microsoft.com`) |
| `pbk=...` | `reality-opts.public-key` | REALITY public key |
| `sid=...` | `reality-opts.short-id` | REALITY short ID |
| `fp=...` | `client-fingerprint` | TLS fingerprint (default `chrome`) |

Create a **UTF-8** file named `kuaitun.yaml` (on Windows, ensure the extension is `.yaml` and not `.yaml.txt`), paste the battle-tested template below, and replace the `<...>` placeholders with your own values:

```yaml
mixed-port: 7897
allow-lan: false
mode: rule
log-level: info
ipv6: false

dns:
  enable: true
  respect-rules: true
  enhanced-mode: fake-ip
  fake-ip-range: 198.18.0.1/16
  default-nameserver:
    - 223.5.5.5
    - 119.29.29.29
  proxy-server-nameserver:
    - 223.5.5.5
    - 119.29.29.29
  direct-nameserver:
    - 223.5.5.5
    - 119.29.29.29
  nameserver:
    - [https://1.1.1.1/dns-query](https://1.1.1.1/dns-query)
    - [https://8.8.8.8/dns-query](https://8.8.8.8/dns-query)
  nameserver-policy:
    "geosite:cn,private":
      - 223.5.5.5
      - 119.29.29.29
    "+.youtube.com,+.youtu.be,+.ytimg.com,+.googlevideo.com,+.ggpht.com,+.google.com,+.gstatic.com,+.googleapis.com,+.gvt1.com,+.gvt2.com":
      - [https://1.1.1.1/dns-query](https://1.1.1.1/dns-query)
      - [https://8.8.8.8/dns-query](https://8.8.8.8/dns-query)

proxies:
  - name: "kuaitun"
    type: vless
    server: <YOUR_SERVER_IP>
    port: 443
    uuid: "<YOUR_UUID>"
    network: tcp
    udp: true
    tls: true
    flow: xtls-rprx-vision
    servername: "[www.microsoft.com](https://www.microsoft.com)"
    reality-opts:
      public-key: "<YOUR_PUBLIC_KEY>"
      short-id: "<YOUR_SHORT_ID>"
      support-x25519mlkem768: true
    client-fingerprint: chrome

proxy-groups:
  - name: "PROXY"
    type: select
    proxies:
      - "kuaitun"
      - DIRECT

rules:
  # Reject UDP 443 (QUIC) so browsers fall back to TCP (HTTP/2), which is more stable over proxies
  - AND,((NETWORK,UDP),(DST-PORT,443)),REJECT
  - GEOSITE,private,DIRECT
  # Lock YouTube / Google & static domains to PROXY before geosite:cn so @cn entries do not hijack them
  - DOMAIN-SUFFIX,youtube.com,PROXY
  - DOMAIN-SUFFIX,youtu.be,PROXY
  - DOMAIN-SUFFIX,ytimg.com,PROXY
  - DOMAIN-SUFFIX,googlevideo.com,PROXY
  - DOMAIN-SUFFIX,ggpht.com,PROXY
  - DOMAIN-SUFFIX,google.com,PROXY
  - DOMAIN-SUFFIX,gstatic.com,PROXY
  - DOMAIN-SUFFIX,googleapis.com,PROXY
  - DOMAIN-SUFFIX,gvt1.com,PROXY
  - DOMAIN-SUFFIX,gvt2.com,PROXY
  - GEOSITE,youtube,PROXY
  - GEOSITE,google,PROXY
  - GEOSITE,geolocation-!cn,PROXY
  - GEOSITE,cn,DIRECT
  - GEOIP,LAN,DIRECT,no-resolve
  - GEOIP,CN,DIRECT,no-resolve
  - MATCH,PROXY
```

#### Step 2: Import and enable in Clash Verge Rev

1. Open **Clash Verge Rev** → go to **Profiles** on the left → click **New**.
2. Switch **Type** from `Remote` to **`Local`**, name it `kuaitun`, select your `kuaitun.yaml`, and save.
3. Click the newly created `kuaitun` profile card to activate it.
4. Go to **Proxies** → make sure **Rule** mode is selected at the top → expand **`PROXY`**, select **`kuaitun`**, and run a latency test to verify a numeric millisecond response.
5. Go to **Home / Settings** → toggle **System Proxy** ON.

---

### 3. Six Critical YAML Gotchas to Watch Out For

1. **Always include `support-x25519mlkem768: true` (prevents Timeout)**:
   Starting with newer `Xray-core` releases (`v26.9.8+`), REALITY servers expect the post-quantum `X25519MLKEM768` key share during handshake, while Mihomo does not enable it by default. **Omitting this line causes mobile Shadowrocket and v2rayN to work fine while Clash consistently times out or logs `REALITY authentication failed`.** Also keep your Mihomo core up to date.
2. **Rule order matters (Google / YouTube / non-CN must precede `GEOSITE,cn`)**:
   In some `geosite.dat` builds, Google/YouTube login and asset domains such as `gstatic.com` and `googleapis.com` carry an `@cn` tag. Placing `GEOSITE,cn,DIRECT` before them causes the classic symptom: **YouTube works in Global mode, but fails to load or sign in under Rule mode**.
3. **DNS anti-pollution & `no-resolve`**:
    - Keep `no-resolve` on `GEOIP,CN,DIRECT,no-resolve` so foreign domains do not trigger local DNS lookups before matching proxy rules;
    - When `respect-rules: true` is enabled, `proxy-server-nameserver` must be configured with direct IP DNS servers (e.g., `223.5.5.5`) to avoid circular DNS resolution loops.
4. **Blocking UDP 443 (QUIC) improves desktop YouTube playback**:
   The first rule (`AND,((NETWORK,UDP),(DST-PORT,443)),REJECT`) disables HTTP/3 (QUIC) over UDP and forces Chrome/Edge onto TCP (HTTP/2), preventing buffering stalls on desktop YouTube. Setting `ipv6: false` also avoids slow IPv6 routing on certain ISPs.
5. **Edit inside Clash Verge Rev, not the original desktop file**:
   When importing a `Local` profile, Clash Verge Rev copies the file into its internal directory—later edits to the original file on disk will not take effect. Always right-click the profile card under **Profiles** → **Edit File** → save. Also never omit `proxy-groups:` or `rules:`, or Rule mode will show no `PROXY` group and send all traffic `DIRECT`.
6. **Clock sync, GeoData, and credential security**:
    - **System clock**: REALITY handshakes are sensitive to clock drift. On Windows, run **Sync now** under `Settings → Time & language → Date & time`;
    - **Missing GeoData error**: If saving the YAML complains about missing `geosite.dat` / `geoip.dat`, temporarily switch to **Global** mode and click **Update GeoData** in Settings;
    - **Keep secrets private**: Never commit a `.yaml` file containing your real IP, UUID, `public-key`, or `short-id` to a public Git repository or chat group.

> **Zero-YAML desktop alternative**: If you prefer a desktop GUI without editing YAML, **v2rayN** uses `Xray-core` natively—just copy your `vless://...` URI and press **`Ctrl + V`** in v2rayN.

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
      *(Then delete your cloned `kuaitun` folder manually.)*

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

**7. Mobile Shadowrocket works, but Clash Verge Rev keeps showing Timeout.**
Check these three items:
- Make sure **`support-x25519mlkem768: true`** is present under `reality-opts` (required by newer `Xray-core` servers);
- Ensure Clash Verge Rev is running an up-to-date **Mihomo** core (do not use legacy Clash for Windows);
- Sync your OS clock (Windows `Settings → Time & language → Sync now`).

**8. Clash Verge Rev works in Global mode, but YouTube fails in Rule mode.**
Check these three items:
- Edit the active profile inside Clash Verge Rev (**Profiles → right-click → Edit File**) with the full YAML containing `proxy-groups` and `rules`, then verify the **`PROXY`** group appears under **Proxies → Rule** with `kuaitun` selected;
- Keep YouTube/Google domains and `GEOSITE,geolocation-!cn,PROXY` **before** `GEOSITE,cn,DIRECT`, and keep `no-resolve` on `GEOIP,CN,DIRECT,no-resolve`;
- If saving complains about missing GeoData, switch to Global mode temporarily and click **Update GeoData** in Settings.

---

## Credits & License

- Powered by [XTLS/Xray-core](https://github.com/XTLS/Xray-core) (MPL-2.0)
- Distributed under the [MIT License](./LICENSE)