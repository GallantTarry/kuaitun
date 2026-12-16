#!/usr/bin/env python3
"""
kuaitun - VLESS + Vision + REALITY 一体化隧道工具（服务端 / 客户端合一）
零第三方依赖，支持 Linux / Windows / macOS
"""

from __future__ import annotations

import argparse
import json
import platform
import re
import secrets
import stat
import subprocess
import sys
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
BIN_DIR = BASE_DIR / ".bin"
STATE_DIR = BASE_DIR / ".state"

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
    ("Darwin", "arm64"): "Xray-macos-arm64-v8a.zip",
    ("Darwin", "x86_64"): "Xray-macos-64.zip",
}


def http_get_bytes(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "kuaitun/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def run_cmd(cmd: list[str], capture: bool = True, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, text=True, capture_output=capture, check=check)


def ensure_xray(custom_path: str | None = None) -> Path:
    """检查并按需下载当前平台对应的 Xray-core 二进制文件"""
    if custom_path:
        p = Path(custom_path).expanduser().resolve()
        if not p.exists():
            sys.exit(f"[kuaitun] 指定的 xray 路径不存在: {p}")
        return p

    system = platform.system()
    machine = platform.machine().lower()
    exe_name = "xray.exe" if system == "Windows" else "xray"
    xray_bin = BIN_DIR / exe_name

    if xray_bin.exists():
        return xray_bin

    asset = ASSET_MAP.get((system, machine))
    if not asset:
        sys.exit(f"[kuaitun] 暂未适配该平台架构: {system} / {machine}")

    BIN_DIR.mkdir(parents=True, exist_ok=True)
    zip_path = BIN_DIR / asset
    url = f"{XRAY_RELEASE_BASE}/{asset}"
    print(f"[kuaitun] 正在下载内核 {asset} ...")
    try:
        zip_path.write_bytes(http_get_bytes(url, timeout=60))
    except Exception as e:
        sys.exit(
            f"[kuaitun] 下载 Xray-core 失败: {e}\n"
            f"提示: 若当前网络访问 GitHub 受限，可手动下载 {asset} 解压到 {BIN_DIR}，或通过 --xray-path 指定。"
        )

    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(BIN_DIR)
    zip_path.unlink(missing_ok=True)

    if system != "Windows":
        xray_bin.chmod(xray_bin.stat().st_mode | stat.S_IEXEC)

    print(f"[kuaitun] 内核就绪: {xray_bin}")
    return xray_bin


def parse_x25519(output: str) -> tuple[str, str]:
    """兼容 Xray 新旧版本的 x25519 输出字段"""
    priv = re.search(r"Private\s*key:\s*(\S+)", output, re.IGNORECASE)
    pub = re.search(r"(?:Public\s*key|Password)(?:\s*\([^)]*\))?:\s*(\S+)", output, re.IGNORECASE)
    if not priv or not pub:
        sys.exit(f"[kuaitun] 无法解析 x25519 输出:\n{output}")
    return priv.group(1), pub.group(1)


def detect_public_ip() -> str:
    for url in ("https://api.ipify.org", "https://ifconfig.me/ip"):
        try:
            ip = http_get_bytes(url, timeout=10).decode().strip()
            if ip:
                return ip
        except Exception:
            continue
    sys.exit("[kuaitun] 自动检测公网 IP 失败，请使用 --host 手动指定服务器公网 IP。")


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
            print("[kuaitun] 已开启 Linux BBR 拥塞控制")
    except Exception as e:
        print(f"[kuaitun] 开启 BBR 跳过（通常需要 sudo 权限）: {e}")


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
    print(f"[kuaitun] 已生成新凭据并保存到 {SERVER_CRED_FILE}")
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
    print("kuaitun 节点链接（手机端 Shadowrocket / Stash 可直接导入）：")
    print(uri)
    print("=" * 72)
    print("\n本地电脑首次连接命令：")
    print(f'  kuaitun connect --uri "{uri}" --sys-proxy')
    print("（首次连接后会自动记住凭据，以后直接运行 kuaitun connect --sys-proxy 即可）\n")


def install_systemd_service(xray_bin: Path, cfg_path: Path) -> None:
    if platform.system() != "Linux":
        sys.exit("[kuaitun] --daemon 仅支持 Linux systemd 环境")
    unit = f"""[Unit]
Description=kuaitun Tunnel Service (Xray VLESS REALITY)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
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
    print(f"[kuaitun] systemd 守护服务 {SERVICE_NAME}.service 已启动并设为开机自启")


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
    run_cmd([str(xray_bin), "run", "-test", "-c", str(SERVER_CFG_FILE)], capture=False)

    if args.daemon:
        install_systemd_service(xray_bin, SERVER_CFG_FILE)
        print_share_info(cred)
    else:
        print_share_info(cred)
        print(f"[kuaitun] 前台运行中，监听 TCP {cred['port']}（按 Ctrl+C 停止）...")
        try:
            subprocess.run([str(xray_bin), "run", "-c", str(SERVER_CFG_FILE)])
        except KeyboardInterrupt:
            print("\n[kuaitun] 服务端已停止")


class WindowsSystemProxy:
    """在 Windows 下自动设置并在退出时还原系统 HTTP 代理"""

    REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Internet Settings"

    def __init__(self, enabled: bool, proxy_addr: str) -> None:
        self.enabled = enabled and platform.system() == "Windows"
        self.proxy_addr = proxy_addr
        self.prev_enable: int | None = None
        self.prev_server: str | None = None
        self.active = False

    def _notify(self) -> None:
        import ctypes

        wininet = ctypes.windll.wininet
        wininet.InternetSetOptionW(0, 39, 0, 0)  # INTERNET_OPTION_SETTINGS_CHANGED
        wininet.InternetSetOptionW(0, 37, 0, 0)  # INTERNET_OPTION_REFRESH

    def __enter__(self) -> "WindowsSystemProxy":
        if not self.enabled:
            return self
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self.REG_PATH, 0, winreg.KEY_ALL_ACCESS) as key:
            try:
                self.prev_enable = winreg.QueryValueEx(key, "ProxyEnable")[0]
            except FileNotFoundError:
                self.prev_enable = 0
            try:
                self.prev_server = winreg.QueryValueEx(key, "ProxyServer")[0]
            except FileNotFoundError:
                self.prev_server = ""

            winreg.SetValueEx(key, "ProxyEnable", 0, winreg.REG_DWORD, 1)
            winreg.SetValueEx(key, "ProxyServer", 0, winreg.REG_SZ, self.proxy_addr)
            winreg.SetValueEx(
                key,
                "ProxyOverride",
                0,
                winreg.REG_SZ,
                "localhost;127.*;10.*;172.16.*;192.168.*;<local>",
            )
        self._notify()
        self.active = True
        print(f"[kuaitun] 已接管 Windows 系统代理 -> {self.proxy_addr}")
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        if not self.active:
            return
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self.REG_PATH, 0, winreg.KEY_ALL_ACCESS) as key:
            winreg.SetValueEx(key, "ProxyEnable", 0, winreg.REG_DWORD, int(self.prev_enable or 0))
            if self.prev_server is not None:
                winreg.SetValueEx(key, "ProxyServer", 0, winreg.REG_SZ, str(self.prev_server))
        self._notify()
        print("[kuaitun] 已还原 Windows 系统代理设置")


def parse_vless_uri(uri: str) -> dict:
    u = urllib.parse.urlsplit(uri.strip())
    if u.scheme != "vless" or not u.username or not u.hostname:
        sys.exit("[kuaitun] 无效的 vless:// 链接格式")
    q = urllib.parse.parse_qs(u.query)
    try:
        return {
            "host": u.hostname,
            "port": u.port or 443,
            "uuid": u.username,
            "sni": q["sni"][0],
            "public_key": q["pbk"][0],
            "short_id": q["sid"][0],
        }
    except KeyError as e:
        sys.exit(f"[kuaitun] 链接缺少必要参数: {e}")


def cmd_connect(args: argparse.Namespace) -> None:
    xray_bin = ensure_xray(args.xray_path)
    STATE_DIR.mkdir(parents=True, exist_ok=True)

    if args.uri:
        prof = parse_vless_uri(args.uri)
        CLIENT_PROF_FILE.write_text(json.dumps(prof, indent=2), encoding="utf-8")
        print(f"[kuaitun] 节点凭据已保存到 {CLIENT_PROF_FILE}")
    elif CLIENT_PROF_FILE.exists():
        prof = json.loads(CLIENT_PROF_FILE.read_text(encoding="utf-8"))
    else:
        sys.exit('[kuaitun] 首次连接请传入服务端输出的链接：kuaitun connect --uri "vless://..."')

    client_cfg = {
        "log": {"loglevel": "warning"},
        "inbounds": [
            {
                "tag": "socks-in",
                "listen": "127.0.0.1",
                "port": args.socks_port,
                "protocol": "socks",
                "settings": {"udp": True},
            },
            {
                "tag": "http-in",
                "listen": "127.0.0.1",
                "port": args.http_port,
                "protocol": "http",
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
                        "fingerprint": "chrome",
                        "publicKey": prof["public_key"],
                        "shortId": prof["short_id"],
                        "spiderX": "/",
                    },
                },
            }
        ],
    }

    CLIENT_CFG_FILE.write_text(json.dumps(client_cfg, indent=2), encoding="utf-8")
    run_cmd([str(xray_bin), "run", "-test", "-c", str(CLIENT_CFG_FILE)], capture=False)

    http_addr = f"127.0.0.1:{args.http_port}"
    print(f"[kuaitun] 隧道已连接 -> {prof['host']}:{prof['port']} (SNI: {prof['sni']})")
    print(f"  SOCKS5 : 127.0.0.1:{args.socks_port}")
    print(f"  HTTP   : {http_addr}")
    print(f"  验证命令: curl -x http://{http_addr} https://ip.sb")
    print("（按 Ctrl+C 安全断开连接）")

    with WindowsSystemProxy(args.sys_proxy, http_addr):
        try:
            subprocess.run([str(xray_bin), "run", "-c", str(CLIENT_CFG_FILE)])
        except KeyboardInterrupt:
            print("\n[kuaitun] 隧道已断开")


def cmd_uri(_: argparse.Namespace) -> None:
    if not SERVER_CRED_FILE.exists():
        sys.exit("[kuaitun] 未找到服务端凭据，请先执行 kuaitun serve")
    cred = json.loads(SERVER_CRED_FILE.read_text(encoding="utf-8"))
    print_share_info(cred)


def cmd_status(_: argparse.Namespace) -> None:
    print(f"[kuaitun] 工作目录: {BASE_DIR}")
    if platform.system() == "Linux":
        res = run_cmd(["systemctl", "is-active", SERVICE_NAME], check=False)
        state = res.stdout.strip() or "inactive"
        print(f"[kuaitun] systemd 服务 ({SERVICE_NAME}): {state}")
    if SERVER_CRED_FILE.exists():
        cred = json.loads(SERVER_CRED_FILE.read_text(encoding="utf-8"))
        print(f"[kuaitun] 服务端节点: {cred['host']}:{cred['port']} (SNI: {cred['sni']})")
    if CLIENT_PROF_FILE.exists():
        prof = json.loads(CLIENT_PROF_FILE.read_text(encoding="utf-8"))
        print(f"[kuaitun] 本地已存节点: {prof['host']}:{prof['port']} (SNI: {prof['sni']})")


def cmd_stop(_: argparse.Namespace) -> None:
    if platform.system() != "Linux":
        sys.exit("[kuaitun] stop 子命令仅用于停止 Linux systemd 后台服务")
    run_cmd(["systemctl", "stop", SERVICE_NAME], capture=False)
    print(f"[kuaitun] 已停止 {SERVICE_NAME}.service")


def main() -> None:
    parser = argparse.ArgumentParser(prog="kuaitun", description="kuaitun 一体化 VLESS + REALITY 隧道工具")
    sub = parser.add_subparsers(dest="command", required=True)

    p_srv = sub.add_parser("serve", help="服务端初始化并启动")
    p_srv.add_argument("--host", help="指定服务器公网 IP（默认自动检测）")
    p_srv.add_argument("--port", type=int, default=443, help="监听端口（默认 443）")
    p_srv.add_argument("--sni", default="www.microsoft.com", help="伪装目标域名（默认 www.microsoft.com）")
    p_srv.add_argument("--no-bbr", action="store_true", help="跳过开启 Linux BBR")
    p_srv.add_argument("--daemon", action="store_true", help="注册为 systemd 后台常驻服务")
    p_srv.add_argument("--reset", action="store_true", help="强制重新生成 UUID 与 X25519 密钥")
    p_srv.add_argument("--xray-path", help="手动指定本地 xray 可执行文件路径")
    p_srv.set_defaults(func=cmd_serve)

    p_cli = sub.add_parser("connect", help="本地客户端一键连接")
    p_cli.add_argument("--uri", help="服务端生成的 vless:// 链接（首次必填，后续自动记住）")
    p_cli.add_argument("--socks-port", type=int, default=10808, help="本地 SOCKS5 端口（默认 10808）")
    p_cli.add_argument("--http-port", type=int, default=10809, help="本地 HTTP 代理端口（默认 10809）")
    p_cli.add_argument("--sys-proxy", action="store_true", help="自动接管 Windows 系统代理并在退出时还原")
    p_cli.add_argument("--xray-path", help="手动指定本地 xray 可执行文件路径")
    p_cli.set_defaults(func=cmd_connect)

    p_uri = sub.add_parser("uri", help="重新打印服务端分享链接")
    p_uri.set_defaults(func=cmd_uri)

    p_st = sub.add_parser("status", help="查看当前服务与配置状态")
    p_st.set_defaults(func=cmd_status)

    p_stop = sub.add_parser("stop", help="停止 Linux 后台守护服务")
    p_stop.set_defaults(func=cmd_stop)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()