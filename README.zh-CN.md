# kuaitun

[English](README.md) | [简体中文](README.zh-CN.md)

基于 **[Xray-core](https://github.com/XTLS/Xray-core)**（`VLESS + XTLS-Vision + REALITY`）的极简零依赖命令行隧道工具。

在自己的 Linux 服务器上 **1 条命令部署**，在本地电脑上只需敲 **2 个字母（`kt`）即可连接**。不用买域名，不用申请 SSL 证书，也不用自己手写复杂的 JSON 配置文件。

---

## 这个工具帮你做了什么？

平时自己搭代理之所以觉得复杂，是因为要手动下载内核、生成密钥、手写上百行 JSON 配置、设置开机自启，每次上网还要手动开关电脑代理。

`kuaitun` 把服务端和客户端的脏活累活全自动包办了：

- **在你的服务器（Ubuntu / Debian）上**：自动下载 `Xray-core`、自动生成高强度随机密钥、自动开启 Linux BBR 加速、注册后台开机自启，最后吐出一条标准 `vless://...` 链接。
- **在你的电脑（Windows / macOS / Linux）上**：首次连接自动记住链接，以后每天敲个 `kt` 就能直连，自动开启系统代理并启用**国内外智能分流**（国内网站直连不卡顿），用完按 **`Ctrl + C`** 自动断开并干干净净还原电脑设置。

---

## 开始前的准备工作

只需要准备好两样东西：

1. **一台海外 Linux 服务器（VPS）**：推荐 Ubuntu 20.04+ 或 Debian 11+，拥有公网 IP 和 `sudo` 权限（如 Google Cloud、AWS、Vultr 等）。
2. **你的个人电脑**：Windows 10/11、macOS 或 Linux，安装了 **Python 3.9 及以上版本**。
   - **怎么检查有没有装 Python**：打开终端 / PowerShell，输入 `python --version`（macOS / Linux 输入 `python3 --version`），如果显示 `Python 3.x.x` 就没问题。
   - **Windows 小白注意**：如果还没装 Python，去 [python.org](https://www.python.org/downloads/) 下载安装时，**务必勾选安装界面最底部的 `Add python.exe to PATH`**！

---

## 保姆级分步配置教程

### 第一步：在云服务器后台放行 `443` 端口（最关键！）

`kuaitun` 默认使用 **TCP `443`** 端口通信。在启动服务之前，先去你的云厂商网页控制台放行这个端口，否则本地永远连不上：

- **Google Cloud (GCP)**：左侧菜单 → `VPC 网络` → `防火墙` → `创建防火墙规则` → 流量方向选 `入站`，目标选 `网络中的所有实例`（或你的标签），来源 IPv4 范围填 `0.0.0.0/0`，协议和端口勾选 `TCP` 并填 `443` → 保存。
- **AWS EC2**：安全组（Security Groups）→ 入站规则 → 添加规则 → 类型选 `HTTPS`（端口 `443`），源选 `0.0.0.0/0`。
- **其他云厂商（Vultr / 阿里云 / 腾讯云等）**：在安全组或防火墙页面放行入站 `TCP 443`。
- **如果服务器里开启了 Ubuntu 自带防火墙 UFW**：登录服务器后再补跑一句 `sudo ufw allow 443/tcp`。

> **提示**：如果你的服务器 `443` 端口已经被 Nginx 等网站占用了，可以随便换一个端口（比如 `8443`），只要防火墙放行 `8443`，并在第二步命令末尾加上 `--port 8443` 即可。

---

### 第二步：部署你的 Linux 服务器

用 SSH 登录到你的 Ubuntu / Debian 服务器，依次执行下面 4 行命令：

```bash
git clone https://github.com/GallantTarry/kuaitun.git
cd kuaitun
./install.sh
sudo kt serve --daemon
```

脚本会自动完成以下全部工作：
1. 注册全局命令 `kuaitun` 和短命令 `kt`（服务器无需安装 `pip`）。
2. 自动下载适配服务器 CPU 的官方 `Xray-core` 内核。
3. 自动开启 Linux TCP BBR 拥塞控制加速。
4. 自动生成你的专属 `UUID`、`X25519` 公私钥与 `shortId`。
5. 注册 `systemd` 后台常驻服务（`kuaitun.service`），崩溃自动重启，服务器重启自动拉起。
6. 在屏幕上打印出一段以 **`vless://...`** 开头的节点分享链接。

**把整条 `vless://...` 链接完整复制保存下来**，第四步会用到。

> **安全提醒**：请妥善保管这条链接，不要公开分享，拿到链接的人就能通过你的服务器联网。

---

### 第三步：在本地电脑上安装 `kuaitun`

在你的电脑上打开 **PowerShell / 命令提示符**（Windows）或 **终端**（macOS / Linux），执行：

```bash
git clone https://github.com/GallantTarry/kuaitun.git
cd kuaitun
pip install .
```

*（如果 macOS / Linux 提示找不到 `pip`，改用 `pip3 install .` 或 `python3 -m pip install .`。）*

运行下面这句，看到版本号就说明装好了：

```bash
kt --version
```

#### 如果国内网络连不上 GitHub：如何手动放好本地 `Xray-core`？

首次运行 `kt` 时，程序会自动去 GitHub 下载 `Xray-core`。如果你当前电脑直连 GitHub 超时或下载失败，只需手动放一次内核文件，以后永远不用再下：

1. 前往 [XTLS/Xray-core Releases](https://github.com/XTLS/Xray-core/releases) 下载对应你电脑系统的压缩包：
   - Windows 64 位：`Xray-windows-64.zip`
   - macOS 苹果芯片（M1/M2/M3/M4）：`Xray-macos-arm64-v8a.zip`
   - macOS Intel 芯片：`Xray-macos-64.zip`
   - Linux 64 位：`Xray-linux-64.zip`
2. 把压缩包里的 **`xray.exe`**（macOS/Linux 为 **`xray`**）、**`geoip.dat`**、**`geosite.dat`** 这 3 个文件解压放到下面这个文件夹（如果没有就自己新建）：
   - **Windows**：`C:\Users\你的Windows用户名\.kuaitun\bin\`
   - **macOS / Linux**：`~/.kuaitun/bin/`
   - *（或者直接丢进你克隆下来的 `kuaitun` 仓库里的 `.bin` 文件夹也行。）*
3. 输入 `kt status` 检查一下，看到 `Xray Bin : ... (geo assets ready)` 就表示本地内核和智能分流库全部就绪！

---

### 第四步：连接服务器与日常使用

#### 首次连接（只需输一次链接）

把第二步从服务器复制的 `vless://...` 链接粘贴进来，**注意两端一定要加上英文双引号**：

```bash
kt "vless://你的UUID@你的服务器IP:443?..."
```

> **小白必看**：链接里带有 `&` 符号，在 Windows PowerShell 或终端里如果不加 `"双引号"`，命令会被截断报错！

首次连接成功后，`kuaitun` 会把你的服务器配置自动存进本地。

#### 以后每天怎么用？

以后再也不用翻找那串长链接了，随时打开终端，只敲两个字母回车：

```bash
kt
```

常见三种用法：
- **日常默认模式（`kt`）**：**智能分流 + 自动接管系统代理**。刷国内网站（B 站、淘宝、微信等）和局域网直接走本地宽带不绕路，访问海外网站自动走你的服务器隧道。
- **全局模式（`kt -g`）**：**所有流量**强制走你的服务器（适合检查出口 IP，或访问个别没被规则收录的网站）。
- **纯端口模式（`kt --no-proxy`）**：只在本机开放 `SOCKS5 (127.0.0.1:10808)` 和 `HTTP (127.0.0.1:10809)` 代理端口，不修改系统代理设置。

#### 怎么确认已经连上了？

保持 `kt` 窗口开着不要关，再新开一个终端窗口运行：

```bash
curl -x http://127.0.0.1:10809 https://ip.sb
```

如果返回的 IP 地址变成了**你海外服务器的 IP**，说明隧道已经彻底打通！

#### 怎么安全断开？

在运行 `kt` 的终端窗口里，直接按键盘上的 **`Ctrl + C`**。

程序会优雅断开隧道，并**自动还原 Windows / macOS 的系统代理设置**，不留任何残留。

---

### 第五步：手机端共用同一台服务器（可选）

因为 `kuaitun` 底层使用的是业内通用的 `VLESS + Vision + REALITY` 协议，服务器生成的那条 `vless://...` 链接可以直接导入各种主流客户端使用：

- **iOS**：Shadowrocket（小火箭）、Stash、Streisand、FoXray
- **Android**：v2rayNG、Nekobox、Hiddify
- **电脑图形界面客户端**：v2rayN、Clash Verge Rev / Mihomo Party

随时在服务器上运行 `sudo kt uri` 即可重新打印分享链接，复制导入即可。

---

## 全部命令速查表

### 本地电脑常用命令

| 命令 | 作用说明 |
| :--- | :--- |
| `kt "vless://..."` | 保存节点链接并立即连接（更换服务器时也用这个） |
| `kt` | 使用已保存节点连接（默认智能分流 + 自动接管系统代理） |
| `kt -g` | 全局代理模式连接（所有流量都走服务器） |
| `kt --no-proxy` | 仅开启本地 SOCKS5 (`10808`) 与 HTTP (`10809`) 端口，不改系统代理 |
| `kt --socks-port 1080 --http-port 1081` | 自定义本地监听端口 |
| `kt --xray-path 路径/xray.exe` | 手动指定本地 `Xray-core` 文件路径 |
| `kt status` | 查看当前版本、内核路径、分流库状态与已存节点 |

### Linux 服务器管理命令

> 如果部署时用了 `sudo`，管理服务端时也请保持加上 `sudo`，这样读写的是同一份 `/root/.kuaitun` 配置。

| 命令 | 作用说明 |
| :--- | :--- |
| `sudo kt serve --daemon` | 一键初始化、开启 BBR 并启动 `systemd` 后台常驻服务 |
| `sudo kt serve --daemon --port 8443` | 自定义服务端监听端口（默认 `443`） |
| `sudo kt serve --daemon --sni www.apple.com` | 自定义 REALITY 伪装目标域名（默认 `www.microsoft.com`） |
| `sudo kt serve --daemon --reset` | 强制重新生成 UUID 与密钥（旧链接会立刻失效） |
| `sudo kt uri` | 重新打印服务端 `vless://` 分享链接 |
| `sudo kt status` | 查看后台服务运行状态与当前节点信息 |
| `sudo kt stop` | 停止后台 `systemd` 服务 |

---

## 新手常见问题排查（FAQ）

**1. Windows 安装完 `pip install .` 后，敲 `kt` 提示“无法将 kt 识别为 cmdlet/内部命令”？**
说明安装 Python 时漏勾了环境变量。重新双击 Python 安装包选 **Modify**，勾上 **Add Python to environment variables**，装完重开一个新终端窗口即可。也可以临时用 `python -m kuaitun` 代替 `kt`。

**2. 我直接点了窗口右上角的 `×` 强行关闭，结果现在浏览器所有网页都打不开了！**
因为强行关窗口导致程序没来得及帮你还原电脑的系统代理。3 秒就能恢复：
- **最省事的办法**：重新运行一次 `kt`，等 1 秒钟，再按 **`Ctrl + C`** 正常退出，代理会自动还原。
- **手动恢复（Windows）**：打开 `设置` → `网络和 Internet` → `代理` → `手动设置代理` → 点 `编辑`，把 `使用代理服务器` 关掉并保存。
- **手动恢复（macOS）**：打开 `系统设置` → `网络` → `Wi-Fi` → `详细信息` → `代理`，关掉 `网页代理 (HTTP)` 和 `安全网页代理 (HTTPS)`。

**3. 终端显示 `Connected` 了，但是网页一直转圈打不开？**
九成原因是**云服务器防火墙没放行 `443` 端口**（或你自定义的端口）。请回头核对**第一步**，并登录服务器运行 `sudo kt status`，确认 `kuaitun.service` 显示为 `(active)`。

**4. 浏览器能上外网了，但终端里的 `git`、`curl`、`npm` 还是连不上？**
系统代理只管浏览器和大部分桌面软件，命令行工具通常需要单独设置终端代理环境变量：
- **Windows PowerShell**：`$env:HTTP_PROXY="http://127.0.0.1:10809"; $env:HTTPS_PROXY="http://127.0.0.1:10809"`
- **macOS / Linux**：`export http_proxy=http://127.0.0.1:10809 https_proxy=http://127.0.0.1:10809`

**5. 为什么启动时提示 `falling back to Global Proxy mode`（自动降级为全局模式）？**
智能分流依赖 `geoip.dat` 和 `geosite.dat` 两个规则文件。请确保你把官方 `Xray-core` 压缩包里的这两个 `.dat` 文件和 `xray` 可执行文件放在了同一个目录下。

---

## 致谢与开源协议

- 底层核心：[XTLS/Xray-core](https://github.com/XTLS/Xray-core)（MPL-2.0）
- 本项目基于 [MIT License](LICENSE) 开源