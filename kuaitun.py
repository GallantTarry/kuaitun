#!/usr/bin/env python3
"""
kuaitun - Minimalist all-in-one VLESS + Vision + REALITY tunnel CLI.
Zero third-party dependencies | Linux / Windows / macOS | Powered by Xray-core.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import secrets
import shutil
import signal
import stat
import subprocess
import sys
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

__version__ = "1.0.0"

SCRIPT_DIR = Path(__file__).resolve().parent


def resolve_data_dir() -> Path:
    """
    Resolve runtime data directory:
    1. KUAITUN_HOME environment variable if set.
    2. Local repo directory if a legacy .state folder already exists there.
    3. Default user home directory (~/.kuaitun).
    """
    env_home = os.environ.get("KUAITUN_HOME")
    if env_home:
        return Path(env_home).expanduser().resolve()
    if (SCRIPT_DIR / ".state").exists():
        return SCRIPT_DIR
    return Path.home() / ".kuaitun"


DATA_DIR = resolve_data_dir()
STATE_DIR = DATA_DIR / ".state" if DATA_DIR == SCRIPT_DIR else DATA_DIR / "state"
BIN_DIR = DATA_DIR / ".bin" if DATA_DIR == SCRIPT_DIR else DATA_DIR / "bin"

SERVER_CRED_FILE = STATE_DIR / "server_credentials.json"
SERVER_CFG_FILE = STATE_DIR / "server_config.json"
CLIENT_PROF_FILE = STATE_DIR / "client_profile.json"
CLIENT_CFG_FILE = STATE_DIR / "client_config.json"

SERVICE_NAME = "kuaitun"
XRAY_RELEASE_BASE = "https://github.com/XTLS/Xray-core/releases/latest/download"
ASSET_MAP = {
    ("Linux", "x86_64"): "Xray-linux-64.zip",
    ("Linux", "amd64"): "Xray-linux-64.zip",
    ("Linux", "aarch64"): "Xray-linux-arm64-v8a.zip",
    ("Linux", "arm64"): "Xray-linux-arm64-v8a.zip",
    ("Windows", "amd64"): "Xray-windows-64.zip",
    ("Windows", "x86_64"): "Xray-windows-64.zip",
    ("Windows", "arm64"): "Xray-windows-arm64-v8a.zip",
    ("Darwin", "arm64"): "Xray-macos-arm64-v8a.zip",
    ("Darwin", "x86_64"): "Xray-macos-64.zip",
}
CORE_DIR_MAP = {
    ("Linux", "x86_64"): "linux-amd64",
    ("Linux", "amd64"): "linux-amd64",
    ("Linux", "aarch64"): "linux-arm64",
    ("Linux", "arm64"): "linux-arm64",
    ("Windows", "amd64"): "windows-amd64",
    ("Windows", "x86_64"): "windows-amd64",
    ("Windows", "arm64"): "windows-arm64",
    ("Darwin", "arm64"): "macos-arm64",
    ("Darwin", "x86_64"): "macos-amd64",
}

SUBCOMMANDS = {"serve", "connect", "uri", "status", "stop"}


def http_get_bytes(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": f"kuaitun/{__version__}"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def run_cmd(
    cmd: list[str],
    capture: bool = True,
    check: bool = True,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, text=True, capture_output=capture, check=check, env=env)


def ensure_executable(bin_path: Path) -> Path:
    """Ensure the binary has execute permission on Linux/macOS."""
    if platform.system() != "Windows" and not os.access(bin_path, os.X_OK):
        try:
            bin_path.chmod(bin_path.stat().st_mode | stat.S_IEXEC)
        except PermissionError:
            pass
    return bin_path


def resolve_asset_dir(xray_bin: Path) -> Path:
    """Locate geoip.dat and geosite.dat: env override -> alongside binary -> bundled core/geo."""
    env_dir = os.environ.get("XRAY_LOCATION_ASSET")
    if env_dir:
        return Path(env_dir).expanduser().resolve()
    if (xray_bin.parent / "geoip.dat").exists() and (xray_bin.parent / "geosite.dat").exists():
        return xray_bin.parent
    bundled_geo = SCRIPT_DIR / "core" / "geo"
    if (bundled_geo / "geoip.dat").exists() and (bundled_geo / "geosite.dat").exists():
        return bundled_geo
    return xray_bin.parent


def xray_env(xray_bin: Path) -> dict[str, str]:
    """Ensure Xray-core loads geoip.dat and geosite.dat from the resolved asset directory."""
    env = os.environ.copy()
    env["XRAY_LOCATION_ASSET"] = str(resolve_asset_dir(xray_bin))
    return env


def has_geo_assets(xray_bin: Path) -> bool:
    asset_dir = resolve_asset_dir(xray_bin)
    return (asset_dir / "geoip.dat").exists() and (asset_dir / "geosite.dat").exists()


def find_local_xray(custom_path: str | None = None) -> Path | None:
    """Locate a local Xray-core binary: --xray-path -> bundled core/ -> .bin/ -> ~/.kuaitun/bin/ -> PATH."""
    if custom_path:
        p = Path(custom_path).expanduser().resolve()
        if not p.exists():
            sys.exit(f"[kuaitun] Specified Xray binary not found: {p}")
        return ensure_executable(p)

    system = platform.system()
    machine = platform.machine().lower()
    exe_name = "xray.exe" if system == "Windows" else "xray"

    candidates: list[Path] = []
    core_sub = CORE_DIR_MAP.get((system, machine))
    if core_sub:
        candidates.append(SCRIPT_DIR / "core" / core_sub / exe_name)

    candidates.extend(
        [
            SCRIPT_DIR / ".bin" / exe_name,
            BIN_DIR / exe_name,
            DATA_DIR / ".bin" / exe_name,
        ]
    )

    for path in candidates:
        if path.exists():
            return ensure_executable(path)

    in_path = shutil.which("xray")
    if in_path:
        return ensure_executable(Path(in_path).resolve())

    return None


def ensure_xray(custom_path: str | None = None) -> Path:
    """Use a bundled/local Xray-core binary if available; otherwise download the latest release."""
    found = find_local_xray(custom_path)
    if found:
        return found

    system = platform.system()
    machine = platform.machine().lower()
    exe_name = "xray.exe" if system == "Windows" else "xray"
    asset = ASSET_MAP.get((system, machine))
    if not asset:
        sys.exit(f"[kuaitun] Unsupported platform/architecture: {system} / {machine}")

    BIN_DIR.mkdir(parents=True, exist_ok=True)
    xray_bin = BIN_DIR / exe_name
    zip_path = BIN_DIR / asset
    url = f"{XRAY_RELEASE_BASE}/{asset}"

    print(f"[kuaitun] Local Xray-core not found. Downloading {asset} ...")
    try:
        zip_path.write_bytes(http_get_bytes(url, timeout=60))
    except Exception as e:
        sys.exit(
            f"[kuaitun] Failed to download Xray-core: {e}\n"
            f"Hint: If GitHub is unreachable, manually download {asset}, extract it to "
            f"{BIN_DIR}, or pass --xray-path."
        )

    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(BIN_DIR)
    zip_path.unlink(missing_ok=True)

    ensure_executable(xray_bin)
    print(f"[kuaitun] Xray-core ready: {xray_bin}")
    return xray_bin


def parse_x25519(output: str) -> tuple[str, str]:
    """Parse X25519 key pair across both legacy and modern Xray-core output formats."""
    priv = re.search(r"Private\s*key:\s*(\S+)", output, re.IGNORECASE)
    pub = re.search(r"(?:Public\s*key|Password)(?:\s*\([^)]*\))?:\s*(\S+)", output, re.IGNORECASE)
    if not priv or not pub:
        sys.exit(f"[kuaitun] Failed to parse x25519 output:\n{output}")
    return priv.group(1), pub.group(1)


def detect_public_ip() -> str:
    for url in ("https://api.ipify.org", "https://ifconfig.me/ip"):
        try:
            ip = http_get_bytes(url, timeout=10).decode().strip()
            if ip:
                return ip
        except Exception:
            continue
    sys.exit("[kuaitun] Failed to detect public IP automatically. Pass --host <SERVER_IP> manually.")


def enable_bbr() -> None:
    if platform.system() != "Linux":
        return
    try:
        cur = run_cmd(["sysctl", "-n", "net.ipv4.tcp_congestion_control"]).stdout.strip()
        if cur == "bbr":
            return
        sysctl_conf = Path("/etc/sysctl.conf")
        text = sysctl_conf.read_text(encoding="utf-8") if sysctl_conf.exists() else ""
        lines = []
        if "net.core.default_qdisc=fq" not in text:
            lines.append("net.core.default_qdisc=fq")
        if "net.ipv4.tcp_congestion_control=bbr" not in text:
            lines.append("net.ipv4.tcp_congestion_control=bbr")
        if lines:
            with sysctl_conf.open("a", encoding="utf-8") as f:
                f.write("\n" + "\n".join(lines) + "\n")
            run_cmd(["sysctl", "-p"])
            print("[kuaitun] Enabled Linux TCP BBR congestion control.")
    except Exception as e:
        print(f"[kuaitun] Skipped enabling BBR (usually requires sudo): {e}")


def load_or_create_credentials(
    xray_bin: Path, host: str | None, port: int, sni: str, reset: bool
) -> dict:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    if SERVER_CRED_FILE.exists() and not reset:
        cred = json.loads(SERVER_CRED_FILE.read_text(encoding="utf-8"))
        if host:
            cred["host"] = host
        cred["port"] = port
        cred["sni"] = sni
        SERVER_CRED_FILE.write_text(json.dumps(cred, indent=2), encoding="utf-8")
        return cred

    uid = run_cmd([str(xray_bin), "uuid"]).stdout.strip()
    priv_key, pub_key = parse_x25519(run_cmd([str(xray_bin), "x25519"]).stdout)
    short_id = secrets.token_hex(8)
    server_host = host or detect_public_ip()

    cred = {
        "host": server_host,
        "port": port,
        "sni": sni,
        "uuid": uid,
        "private_key": priv_key,
        "public_key": pub_key,
        "short_id": short_id,
    }
    SERVER_CRED_FILE.write_text(json.dumps(cred, indent=2), encoding="utf-8")
    if platform.system() != "Windows":
        SERVER_CRED_FILE.chmod(0o600)
    print(f"[kuaitun] Generated new server credentials -> {SERVER_CRED_FILE}")
    return cred


def build_vless_uri(cred: dict, tag: str = "kuaitun") -> str:
    params = urllib.parse.urlencode(
        {
            "encryption": "none",
            "flow": "xtls-rprx-vision",
            "security": "reality",
            "sni": cred["sni"],
            "fp": "chrome",
            "pbk": cred["public_key"],
            "sid": cred["short_id"],
            "type": "tcp",
        }
    )
    return f"vless://{cred['uuid']}@{cred['host']}:{cred['port']}?{params}#{urllib.parse.quote(tag)}"


def print_share_info(cred: dict) -> None:
    uri = build_vless_uri(cred)
    print("\n" + "=" * 72)
    print("kuaitun Share URI (compatible with Shadowrocket / Stash / v2rayN / v2rayNG):")
    print(uri)
    print("=" * 72)
    print("\nFirst-time connection on your local computer:")
    print(f'  kt "{uri}"')
    print("\nDaily usage afterward (auto system proxy + smart routing):")
    print("  kt           # Smart routing (CN/LAN direct)")
    print("  kt -g        # Global proxy mode\n")


def install_systemd_service(xray_bin: Path, cfg_path: Path) -> None:
    if platform.system() != "Linux":
        sys.exit("[kuaitun] --daemon is only supported on Linux systemd environments.")
    unit = f"""[Unit]
Description=kuaitun Tunnel Service (Xray VLESS REALITY)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
Environment=XRAY_LOCATION_ASSET={resolve_asset_dir(xray_bin)}
ExecStart={xray_bin} run -c {cfg_path}
Restart=always
RestartSec=3
LimitNOFILE=65536

[Install]
WantedBy=multi-user.target
"""
    service_file = Path(f"/etc/systemd/system/{SERVICE_NAME}.service")
    service_file.write_text(unit, encoding="utf-8")
    run_cmd(["systemctl", "daemon-reload"], capture=False)
    run_cmd(["systemctl", "enable", "--now", SERVICE_NAME], capture=False)
    run_cmd(["systemctl", "restart", SERVICE_NAME], capture=False)
    print(f"[kuaitun] systemd service {SERVICE_NAME}.service is active and enabled on boot.")


def cmd_serve(args: argparse.Namespace) -> None:
    xray_bin = ensure_xray(args.xray_path)
    if not args.no_bbr:
        enable_bbr()

    cred = load_or_create_credentials(xray_bin, args.host, args.port, args.sni, args.reset)

    server_cfg = {
        "log": {"loglevel": "warning"},
        "inbounds": [
            {
                "listen": "0.0.0.0",
                "port": cred["port"],
                "protocol": "vless",
                "settings": {
                    "clients": [{"id": cred["uuid"], "flow": "xtls-rprx-vision"}],
                    "decryption": "none",
                },
                "streamSettings": {
                    "network": "tcp",
                    "security": "reality",
                    "realitySettings": {
                        "show": False,
                        "target": f"{cred['sni']}:443",
                        "xver": 0,
                        "serverNames": [cred["sni"]],
                        "privateKey": cred["private_key"],
                        "shortIds": [cred["short_id"]],
                    },
                },
                "sniffing": {"enabled": True, "destOverride": ["http", "tls", "quic"]},
            }
        ],
        "outbounds": [
            {"protocol": "freedom", "tag": "direct"},
            {"protocol": "blackhole", "tag": "block"},
        ],
    }

    SERVER_CFG_FILE.write_text(json.dumps(server_cfg, indent=2), encoding="utf-8")
    env = xray_env(xray_bin)
    run_cmd([str(xray_bin), "run", "-test", "-c", str(SERVER_CFG_FILE)], capture=False, env=env)

    if args.daemon:
        install_systemd_service(xray_bin, SERVER_CFG_FILE)
        print_share_info(cred)
    else:
        print_share_info(cred)
        print(f"[kuaitun] Server running in foreground on TCP {cred['port']} (press Ctrl+C to stop)...")
        try:
            subprocess.run([str(xray_bin), "run", "-c", str(SERVER_CFG_FILE)], env=env)
        except KeyboardInterrupt:
            print("\n[kuaitun] Server stopped.")


class SystemProxy:
    """Context manager to configure and cleanly restore OS system proxy on Windows and macOS."""

    WIN_REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Internet Settings"

    def __init__(self, enabled: bool, host: str, port: int) -> None:
        self.enabled = enabled
        self.host = host
        self.port = port
        self.proxy_addr = f"{host}:{port}"
        self.system = platform.system()
        self.active = False

        # Saved Windows registry state
        self._win_prev_enable: int = 0
        self._win_prev_server: str = ""
        self._win_prev_override: str | None = None

        # Saved macOS network service proxy state: {service: {"web": (...), "secure": (...)}}
        self._mac_prev: dict[str, dict[str, tuple[bool, str, str]]] = {}

    def _win_notify(self) -> None:
        import ctypes

        wininet = ctypes.windll.wininet
        wininet.InternetSetOptionW(0, 39, 0, 0)  # INTERNET_OPTION_SETTINGS_CHANGED
        wininet.InternetSetOptionW(0, 37, 0, 0)  # INTERNET_OPTION_REFRESH

    def _enter_windows(self) -> None:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self.WIN_REG_PATH, 0, winreg.KEY_ALL_ACCESS) as key:
            try:
                self._win_prev_enable = int(winreg.QueryValueEx(key, "ProxyEnable")[0])
            except FileNotFoundError:
                self._win_prev_enable = 0
            try:
                self._win_prev_server = str(winreg.QueryValueEx(key, "ProxyServer")[0])
            except FileNotFoundError:
                self._win_prev_server = ""
            try:
                self._win_prev_override = str(winreg.QueryValueEx(key, "ProxyOverride")[0])
            except FileNotFoundError:
                self._win_prev_override = None

            winreg.SetValueEx(key, "ProxyEnable", 0, winreg.REG_DWORD, 1)
            winreg.SetValueEx(key, "ProxyServer", 0, winreg.REG_SZ, self.proxy_addr)
            winreg.SetValueEx(
                key,
                "ProxyOverride",
                0,
                winreg.REG_SZ,
                "localhost;127.*;10.*;172.16.*;192.168.*;<local>",
            )
        self._win_notify()
        self.active = True
        print(f"[kuaitun] Windows system proxy enabled -> {self.proxy_addr}")

    def _exit_windows(self) -> None:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self.WIN_REG_PATH, 0, winreg.KEY_ALL_ACCESS) as key:
            winreg.SetValueEx(key, "ProxyEnable", 0, winreg.REG_DWORD, self._win_prev_enable)
            winreg.SetValueEx(key, "ProxyServer", 0, winreg.REG_SZ, self._win_prev_server)
            if self._win_prev_override is not None:
                winreg.SetValueEx(key, "ProxyOverride", 0, winreg.REG_SZ, self._win_prev_override)
        self._win_notify()
        print("[kuaitun] Windows system proxy restored.")

    @staticmethod
    def _mac_parse_proxy(out: str) -> tuple[bool, str, str]:
        enabled = bool(re.search(r"^Enabled:\s*Yes", out, re.MULTILINE))
        srv_m = re.search(r"^Server:\s*(.*)$", out, re.MULTILINE)
        port_m = re.search(r"^Port:\s*(.*)$", out, re.MULTILINE)
        return enabled, (srv_m.group(1).strip() if srv_m else ""), (port_m.group(1).strip() if port_m else "0")

    def _mac_active_services(self) -> list[str]:
        res = run_cmd(["networksetup", "-listallnetworkservices"], check=False)
        if res.returncode != 0:
            return []
        services = [
            line.strip()
            for line in res.stdout.splitlines()[1:]
            if line.strip() and not line.startswith("*")
        ]
        active: list[str] = []
        for svc in services:
            info = run_cmd(["networksetup", "-getinfo", svc], check=False).stdout
            if re.search(r"^IP address:\s*\d+\.\d+\.\d+\.\d+", info, re.MULTILINE):
                active.append(svc)
        if not active and "Wi-Fi" in services:
            active.append("Wi-Fi")
        return active

    def _enter_macos(self) -> None:
        services = self._mac_active_services()
        if not services:
            print("[kuaitun] No active macOS network service detected; skipping system proxy setup.")
            return
        for svc in services:
            web_out = run_cmd(["networksetup", "-getwebproxy", svc], check=False).stdout
            sec_out = run_cmd(["networksetup", "-getsecurewebproxy", svc], check=False).stdout
            self._mac_prev[svc] = {
                "web": self._mac_parse_proxy(web_out),
                "secure": self._mac_parse_proxy(sec_out),
            }
            run_cmd(["networksetup", "-setwebproxy", svc, self.host, str(self.port)], check=False)
            run_cmd(["networksetup", "-setsecurewebproxy", svc, self.host, str(self.port)], check=False)
        self.active = True
        print(f"[kuaitun] macOS system proxy enabled ({', '.join(services)}) -> {self.proxy_addr}")

    def _exit_macos(self) -> None:
        for svc, prev in self._mac_prev.items():
            w_on, w_srv, w_port = prev["web"]
            s_on, s_srv, s_port = prev["secure"]
            if w_on and w_srv:
                run_cmd(["networksetup", "-setwebproxy", svc, w_srv, w_port], check=False)
            else:
                run_cmd(["networksetup", "-setwebproxystate", svc, "off"], check=False)
            if s_on and s_srv:
                run_cmd(["networksetup", "-setsecurewebproxy", svc, s_srv, s_port], check=False)
            else:
                run_cmd(["networksetup", "-setsecurewebproxystate", svc, "off"], check=False)
        print("[kuaitun] macOS system proxy restored.")

    def __enter__(self) -> "SystemProxy":
        if not self.enabled:
            return self
        if self.system == "Windows":
            self._enter_windows()
        elif self.system == "Darwin":
            self._enter_macos()
        else:
            print(
                f"[kuaitun] Shell proxy hint: "
                f"export http_proxy=http://{self.proxy_addr} https_proxy=http://{self.proxy_addr}"
            )
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        if not self.active:
            return
        if self.system == "Windows":
            self._exit_windows()
        elif self.system == "Darwin":
            self._exit_macos()


def parse_vless_uri(uri: str) -> dict:
    u = urllib.parse.urlsplit(uri.strip())
    if u.scheme != "vless" or not u.username or not u.hostname:
        sys.exit("[kuaitun] Invalid vless:// URI format.")
    q = urllib.parse.parse_qs(u.query)
    try:
        return {
            "host": u.hostname,
            "port": u.port or 443,
            "uuid": u.username,
            "sni": q["sni"][0],
            "public_key": q["pbk"][0],
            "short_id": q["sid"][0],
            "fingerprint": q.get("fp", ["chrome"])[0],
        }
    except KeyError as e:
        sys.exit(f"[kuaitun] Missing required query parameter in URI: {e}")


def build_client_config(
    prof: dict, socks_port: int, http_port: int, smart_routing: bool
) -> dict:
    cfg: dict = {
        "log": {"loglevel": "warning"},
        "inbounds": [
            {
                "tag": "socks-in",
                "listen": "127.0.0.1",
                "port": socks_port,
                "protocol": "socks",
                "settings": {"udp": True},
                "sniffing": {"enabled": True, "destOverride": ["http", "tls", "quic"]},
            },
            {
                "tag": "http-in",
                "listen": "127.0.0.1",
                "port": http_port,
                "protocol": "http",
                "sniffing": {"enabled": True, "destOverride": ["http", "tls", "quic"]},
            },
        ],
        "outbounds": [
            {
                "tag": "proxy",
                "protocol": "vless",
                "settings": {
                    "vnext": [
                        {
                            "address": prof["host"],
                            "port": int(prof["port"]),
                            "users": [
                                {
                                    "id": prof["uuid"],
                                    "encryption": "none",
                                    "flow": "xtls-rprx-vision",
                                }
                            ],
                        }
                    ]
                },
                "streamSettings": {
                    "network": "tcp",
                    "security": "reality",
                    "realitySettings": {
                        "serverName": prof["sni"],
                        "fingerprint": prof.get("fingerprint", "chrome"),
                        "publicKey": prof["public_key"],
                        "shortId": prof["short_id"],
                        "spiderX": "/",
                    },
                },
            },
            {"tag": "direct", "protocol": "freedom"},
            {"tag": "block", "protocol": "blackhole"},
        ],
    }

    if smart_routing:
        # Use AsIs so polluted local DNS never feeds fake IPs into geoip rules.
        # Match private LAN first, then lock non-CN services (Google, Gemini, GitHub, etc.)
        # to proxy BEFORE geosite:cn so @cn edge entries cannot hijack foreign domains.
        cfg["routing"] = {
            "domainStrategy": "AsIs",
            "rules": [
                {
                    "type": "field",
                    "domain": ["geosite:private"],
                    "outboundTag": "direct",
                },
                {
                    "type": "field",
                    "ip": ["geoip:private"],
                    "outboundTag": "direct",
                },
                {
                    "type": "field",
                    "domain": ["geosite:geolocation-!cn"],
                    "outboundTag": "proxy",
                },
                {
                    "type": "field",
                    "domain": ["geosite:cn"],
                    "outboundTag": "direct",
                },
                {
                    "type": "field",
                    "ip": ["geoip:cn"],
                    "outboundTag": "direct",
                },
            ],
        }
    return cfg


def cmd_connect(args: argparse.Namespace) -> None:
    xray_bin = ensure_xray(args.xray_path)
    STATE_DIR.mkdir(parents=True, exist_ok=True)

    uri = args.uri_pos or args.uri
    if uri:
        prof = parse_vless_uri(uri)
        CLIENT_PROF_FILE.write_text(json.dumps(prof, indent=2), encoding="utf-8")
        print(f"[kuaitun] Saved profile -> {CLIENT_PROF_FILE}")
    elif CLIENT_PROF_FILE.exists():
        prof = json.loads(CLIENT_PROF_FILE.read_text(encoding="utf-8"))
    else:
        sys.exit('[kuaitun] No saved profile found. Connect with your URI first: kt "vless://..."')

    smart_routing = not args.global_mode
    if smart_routing and not has_geo_assets(xray_bin):
        print("[kuaitun] geoip.dat / geosite.dat not found; falling back to Global Proxy mode.")
        smart_routing = False

    client_cfg = build_client_config(prof, args.socks_port, args.http_port, smart_routing)
    CLIENT_CFG_FILE.write_text(json.dumps(client_cfg, indent=2), encoding="utf-8")

    env = xray_env(xray_bin)
    run_cmd([str(xray_bin), "run", "-test", "-c", str(CLIENT_CFG_FILE)], capture=False, env=env)

    mode_label = "Smart Routing (CN/LAN Direct)" if smart_routing else "Global Proxy"
    http_addr = f"127.0.0.1:{args.http_port}"
    print(f"[kuaitun] Connected -> {prof['host']}:{prof['port']} | Mode: {mode_label}")
    print(f"  SOCKS5 : 127.0.0.1:{args.socks_port}")
    print(f"  HTTP   : {http_addr}")
    print(f"  Verify : curl -x http://{http_addr} https://ip.sb")
    print("(Press Ctrl+C to disconnect and cleanly restore system proxy)")

    def _handle_sigterm(signum, frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, _handle_sigterm)

    use_sys_proxy = not args.no_proxy
    with SystemProxy(use_sys_proxy, "127.0.0.1", args.http_port):
        try:
            subprocess.run([str(xray_bin), "run", "-c", str(CLIENT_CFG_FILE)], env=env)
        except KeyboardInterrupt:
            print("\n[kuaitun] Tunnel disconnected.")


def cmd_uri(_: argparse.Namespace) -> None:
    if not SERVER_CRED_FILE.exists():
        sys.exit("[kuaitun] No server credentials found. Run `sudo kt serve --daemon` first.")
    cred = json.loads(SERVER_CRED_FILE.read_text(encoding="utf-8"))
    print_share_info(cred)


def cmd_status(_: argparse.Namespace) -> None:
    print(f"[kuaitun] Version  : v{__version__}")
    print(f"[kuaitun] Script   : {Path(__file__).resolve()}")
    print(f"[kuaitun] Data Dir : {DATA_DIR}")
    found = find_local_xray()
    if found:
        geo = "geo assets ready" if has_geo_assets(found) else "missing geoip.dat/geosite.dat"
        print(f"[kuaitun] Xray Bin : {found} ({geo})")
    else:
        print(f"[kuaitun] Xray Bin : not installed (will auto-download to {BIN_DIR})")
    if platform.system() == "Linux":
        res = run_cmd(["systemctl", "is-active", SERVICE_NAME], check=False)
        state = res.stdout.strip() or "inactive"
        print(f"[kuaitun] systemd  : {SERVICE_NAME}.service ({state})")
    if SERVER_CRED_FILE.exists():
        cred = json.loads(SERVER_CRED_FILE.read_text(encoding="utf-8"))
        print(f"[kuaitun] Server   : {cred['host']}:{cred['port']} (SNI: {cred['sni']})")
    if CLIENT_PROF_FILE.exists():
        prof = json.loads(CLIENT_PROF_FILE.read_text(encoding="utf-8"))
        print(f"[kuaitun] Profile  : {prof['host']}:{prof['port']} (SNI: {prof['sni']})")


def cmd_stop(_: argparse.Namespace) -> None:
    if platform.system() != "Linux":
        sys.exit("[kuaitun] The `stop` command is only for stopping the Linux systemd service.")
    run_cmd(["systemctl", "stop", SERVICE_NAME], capture=False)
    print(f"[kuaitun] Stopped {SERVICE_NAME}.service.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="kuaitun",
        description="kuaitun - Minimalist all-in-one VLESS + Vision + REALITY tunnel CLI",
        epilog=(
            "Quick examples:\n"
            '  kt "vless://..."         Save server URI and connect\n'
            "  kt                       Connect with smart routing + auto system proxy\n"
            "  kt -g                    Connect in global proxy mode\n"
            "  sudo kt serve --daemon   Deploy as a background service on Linux"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("-V", "--version", action="version", version=f"kuaitun {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_srv = sub.add_parser("serve", help="Initialize and start the tunnel server")
    p_srv.add_argument("--host", help="Server public IP (auto-detected by default)")
    p_srv.add_argument("--port", type=int, default=443, help="Listening TCP port (default: 443)")
    p_srv.add_argument("--sni", default="www.microsoft.com", help="REALITY target domain (default: www.microsoft.com)")
    p_srv.add_argument("--no-bbr", action="store_true", help="Skip enabling Linux TCP BBR")
    p_srv.add_argument("--daemon", action="store_true", help="Install and start as a Linux systemd service")
    p_srv.add_argument("--reset", action="store_true", help="Regenerate UUID, X25519 keys, and shortId")
    p_srv.add_argument("--xray-path", help="Path to a custom local xray binary")
    p_srv.set_defaults(func=cmd_serve)

    p_cli = sub.add_parser("connect", help="Connect to your server (default subcommand)")
    p_cli.add_argument("uri_pos", nargs="?", help="vless:// URI from server (saved automatically after first run)")
    p_cli.add_argument("--uri", help="Pass vless:// URI via flag (legacy compatibility)")
    p_cli.add_argument("-g", "--global", dest="global_mode", action="store_true", help="Route all traffic through server")
    p_cli.add_argument("--no-proxy", action="store_true", help="Expose local ports only without modifying OS proxy")
    p_cli.add_argument("--sys-proxy", action="store_true", help=argparse.SUPPRESS)
    p_cli.add_argument("--socks-port", type=int, default=10808, help="Local SOCKS5 port (default: 10808)")
    p_cli.add_argument("--http-port", type=int, default=10809, help="Local HTTP proxy port (default: 10809)")
    p_cli.add_argument("--xray-path", help="Path to a custom local xray binary")
    p_cli.set_defaults(func=cmd_connect)

    p_uri = sub.add_parser("uri", help="Print the server share URI again")
    p_uri.set_defaults(func=cmd_uri)

    p_st = sub.add_parser("status", help="Show Xray binary, daemon, and saved profile status")
    p_st.set_defaults(func=cmd_status)

    p_stop = sub.add_parser("stop", help="Stop the Linux systemd background service")
    p_stop.set_defaults(func=cmd_stop)

    return parser


def main(argv: list[str] | None = None) -> None:
    raw_args = list(sys.argv[1:] if argv is None else argv)

    # Shortcut routing: bare `kt`, `kt "vless://..."`, or `kt -g` maps directly to `connect`
    if not raw_args:
        raw_args = ["connect"]
    elif raw_args[0] not in SUBCOMMANDS and raw_args[0] not in ("-h", "--help", "-V", "--version"):
        if raw_args[0].startswith("vless://") or raw_args[0].startswith("-"):
            raw_args = ["connect", *raw_args]

    parser = build_parser()
    args = parser.parse_args(raw_args)
    args.func(args)


if __name__ == "__main__":
    main()
