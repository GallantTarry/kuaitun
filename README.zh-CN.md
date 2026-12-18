# kuaitun

[English](./README.md) | 简体中文

基于 **[Xray-core](https://github.com/XTLS/Xray-core)**（`VLESS + XTLS-Vision + REALITY`）的极简零依赖命令行隧道工具。

**真正开箱即用**：仓库的 `core/` 目录里已经内置了全平台 `Xray-core` 内核和共享智能分流库（`geoip.dat`、`geosite.dat`）。克隆下来直接跑，**无需联网二次下载内核，无需买域名，无需申请证书，也不用手写任何 JSON 配置**。

在你的 Ubuntu 虚拟机上 **1 条命令部署**，在本地电脑上只需敲 **2 个字母（`kt`）即可连接**。

---

## 这个工具包含什么？

- **全平台内核已内置（`core/`）**：直接打包好了 `Linux (x86_64 / ARM64)`、`Windows (x64)`、`macOS (Apple Silicon / Intel)` 五大平台内核，并共用一份 `geoip.dat` 和 `geosite.dat`，离线秒启。
- **零 Python 第三方依赖**：纯 Python 3.9+ 标准库实现，代码透明轻量。
- **服务端一把梭**：自动生成随机密钥、开启 Linux BBR 加速、注册 `systemd` 开机自启，并吐出一条标准 `vless://...` 分享链接。
- **极简日常体验**：本地敲 `kt` 即可直连，自动接管系统代理并开启**国内外智能分流**（国内网站直连不绕路）；用完按 **`Ctrl + C`** 自动断开并无痕还原电脑设置。

---

## 开始前的准备工作

只需要准备好两样东西：

1. **一台海外 Ubuntu / Debian 虚拟机（云服务器）**：拥有公网 IP 和 `sudo` 权限（如 Google Cloud、AWS、Vultr、DigitalOcean 等）。
    - Ubuntu 系统天生自带 Python 3，服务器上不用装任何运行环境。
2. **你的个人电脑**：Windows 10/11、macOS 或 Linux，已安装 **Git** 和 **Python 3.9 及以上版本**。
    - 检查 Python：打开 PowerShell / 终端，输入 `python --version`（macOS/Linux 用 `python3 --version`），看到 `Python 3.x.x` 即可。
    - **Windows 小白注意**：如果还没装 Python，去 [python.org](https://www.python.org/downloads/) 下载安装时，**务必勾选安装界面最底部的 `Add python.exe to PATH`**！

---

## 第一部分：在 Ubuntu 虚拟机上部署（全程约 2 分钟）

假设你手里刚刚拿到一台全新的 Ubuntu 虚拟机，照着下面 4 步依次操作就行：

### 第 1 步：去云厂商后台放行 `443` 端口（最关键！）

`kuaitun` 默认通过 **TCP `443`** 端口通信。动手前，先在云服务器网页控制台放行入站 `TCP 443`，否则本地永远连不上：

- **Google Cloud (GCP)**：左侧菜单 → `VPC 网络` → `防火墙` → `创建防火墙规则` → 流量方向选 `入站`，目标选 `网络中的所有实例`（或你的标签），来源 IPv4 范围填 `0.0.0.0/0`，协议和端口勾选 `TCP` 并填入 `443` → 点击 `创建`。
- **AWS EC2**：`安全组 (Security Groups)` → `入站规则` → `添加规则` → 类型选 `HTTPS`（端口 `443`），源选 `Anywhere-IPv4 (0.0.0.0/0)` → 保存。
- **Vultr / DigitalOcean / 阿里云 / 腾讯云等**：在防火墙或安全组里放行入站 `TCP 443`。
- **如果服务器里开启了 Ubuntu 自带防火墙 UFW**：打开 Ubuntu 终端后再补跑一句 `sudo ufw allow 443/tcp`。

> **443 端口已经被 Nginx 等网站占用了？** 没关系，防火墙随便放行一个其他端口（比如 `8443`），在第 3 步命令末尾加上 `--port 8443` 即可。

### 第 2 步：直接在网页打开 Ubuntu 虚拟机终端（无需配置本地 SSH！）

你**不需要**折腾本地 SSH 密钥，也不需要配置远程开发工具，直接在云厂商网页后台点开虚拟机自带的黑色终端窗口即可：

- **Google Cloud (GCP)**：进入 `Compute Engine` → `虚拟机实例` → 点击你那台 Ubuntu 机器右侧的 **`SSH`** 按钮，直接弹出浏览器终端窗口。
- **AWS EC2**：选中你的实例 → 点击顶部 **`连接 (Connect)`** → 选择 **`EC2 Instance Connect`** → 点击 **`连接`**。
- **Vultr / DigitalOcean / 其他云厂商**：在虚拟机管理页直接点击 **`Console`**（网页控制台）。
- *（可选）* 如果你本来就配好了本地 SSH，当然也可以用自己电脑终端连上去操作。

### 第 3 步：在 Ubuntu 虚拟机终端里直接输入启动

打开黑色终端窗口后，依次复制粘贴下面 4 行命令回车：

```bash
git clone https://github.com/GallantTarry/kuaitun.git
cd kuaitun
bash install.sh
sudo kt serve --daemon
```

*（如果精简版 Ubuntu 提示找不到 `git`，先跑一句 `sudo apt update && sudo apt install -y git` 再克隆。）*

执行 `sudo kt serve --daemon` 后，脚本会自动帮你干完所有事：
1. 直接调用仓库里内置的 `core/linux-amd64/xray`（或 ARM64 内核），无需再下载。
2. 自动开启 Linux **TCP BBR** 拥塞控制，显著提升跨境网速。
3. 自动生成你的专属 `UUID`、`X25519` 密钥对和 `shortId`（保存在 `/root/.kuaitun/state/`）。
4. 注册并启动 `systemd` 后台常驻服务（`kuaitun.service`），24 小时运行，服务器重启也会自动拉起。
5. 在终端里打印出一条以 **`vless://...`** 开头的连接链接。

### 第 4 步：复制节点链接

把屏幕上打印出来的整条 **`vless://...`** 完整复制下来：

```text
vless://xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx@你的服务器IP:443?encryption=none&flow=xtls-rprx-vision&security=reality&...#kuaitun
```

> **保管好这条链接，不要公开泄露**，拿到它的人都能走你的服务器流量。  
> 复制完就可以直接关掉网页终端窗口了，服务已经在 Ubuntu 后台稳稳跑着了（以后忘了链接，随时再点开网页终端敲 `sudo kt uri` 就能重新看）。

---

## 第二部分：在本地电脑上连接使用

回到你自己的 Windows / macOS / Linux 电脑：

### 第 1 步：安装 `kuaitun`

打开 **PowerShell**（Windows）或 **终端**（macOS / Linux），执行：

```bash
git clone https://github.com/GallantTarry/kuaitun.git
cd kuaitun
pip install .
```

*（如果 macOS / Linux 提示没有 `pip`，改用 `pip3 install .` 或 `python3 -m pip install .`。）*

装完后检查一下内置内核和分流库是否就绪：

```bash
kt status
```

看到输出末尾显示 **`(geo assets ready)`** 就说明全部就位：

```text
[kuaitun] Version  : v1.0.0
[kuaitun] Data Dir : C:\Users\你的用户名\.kuaitun
[kuaitun] Xray Bin : ...\core\windows-amd64\xray.exe (geo assets ready)
```

### 第 2 步：首次连接（只需粘贴一次链接）

把第一部分从服务器复制的 `vless://...` 链接粘贴进来，**注意两端必须加上英文双引号**：

```bash
kt "vless://你的UUID@你的服务器IP:443?..."
```

> **小白必看**：链接里包含 `&` 符号，在 PowerShell 或终端里如果不加 `"英文双引号"`，命令会被截断报错！

首次连接成功后，`kuaitun` 会自动把你的节点信息存进本地并立刻连通。

### 第 3 步：以后每天怎么用？

以后再也不用翻找那串长链接了，随时打开终端，只敲两个字母回车：

```bash
kt
```

三种常用模式：
- **`kt`** *（日常推荐）*：**智能分流 + 自动接管系统代理**。刷国内网站（B 站、淘宝、微信等）和访问局域网直接走本地宽带不绕路，访问海外网站自动走你的服务器。
- **`kt -g`**：**全局代理模式**。电脑上**所有流量**全部走你的服务器（适合检查出口 IP，或访问没被规则覆盖的网站）。
- **`kt --no-proxy`**：只在本机开放 `SOCKS5 (127.0.0.1:10808)` 和 `HTTP (127.0.0.1:10809)` 代理端口，不改电脑系统代理。

### 第 4 步：验证连通与安全断开

- **验证是否成功**：保持 `kt` 窗口开着别关，新开一个终端窗口运行：
  ```bash
  curl -x http://127.0.0.1:10809 https://ip.sb
  ```
  如果返回的是**你 Ubuntu 服务器的公网 IP**，说明隧道已经彻底打通！
- **安全断开**：在运行 `kt` 的终端窗口里直接按 **`Ctrl + C`**。程序会优雅断开并**自动还原 Windows / macOS 的系统代理**，干干净净不留残留。

---

## 第三部分：导入手机端（Shadowrocket）与桌面 GUI 客户端（Clash Verge Rev 等）

因为 `kuaitun` 底层使用标准的 `VLESS + XTLS-Vision + REALITY` 协议，同一台服务器生成的 `vless://...` 链接（可在服务端敲 `sudo kt uri` 重新查看）可以直接在手机和主流桌面图形界面客户端里共用：

- **iOS**：Shadowrocket（小火箭）、Stash、Streisand、FoXray
- **Android**：v2rayNG、Nekobox、Hiddify
- **桌面 GUI**：v2rayN（最省事，复制链接后按 `Ctrl + V` 即可一键导入）、Clash Verge Rev / Mihomo Party / FlClash

> **注意**：不要在电脑上**同时开启**命令行 `kt` 和 Clash Verge / v2rayN 的系统代理，两者会互相抢占系统代理设置。

---

### 1. 导入 iOS Shadowrocket（小火箭）

Shadowrocket 原生支持 `VLESS + Vision + REALITY`，导入最省心：

1. **复制链接**：在服务器终端执行 `sudo kt uri`，复制整条 `vless://...` 链接并传到手机（用完建议及时清理聊天记录，勿公开分享）。
2. **自动识别导入**：复制链接后打开 Shadowrocket，通常会直接弹出 **“是否添加剪贴板中的节点”**，点击确定即可；如果没弹窗，点右上角 **`+`**，从剪贴板导入或手动填写。
3. **核对关键参数**（通常会自动解析完整；若连不上，点节点右侧 **`ⓘ`** 确认）：
    - **类型**：`VLESS`
    - **地址 / 端口 / UUID**：与服务端输出一致（默认端口 `443`）
    - **流控（Flow）**：`xtls-rprx-vision`
    - **TLS / Reality**：已开启，且 `SNI`（默认 `www.microsoft.com`）、`公钥（Public Key）`、`Short ID` 和 `uTLS`（`chrome`）与链接完全一致
4. **设置路由模式并测速**：
    - 首页点击 **连通性测试** 确认节点出现毫秒数；
    - **全局路由** 建议选 **配置（Config）**（国内直连、海外走代理）；排障测试时可临时切到 **代理（Proxy）** 确认整条链路是否通畅。

---

### 2. 导入 Clash Verge Rev / Mihomo Party（YAML 完整指南）

> **内核前提（非常重要）**：**已停更的老版 Clash / Clash for Windows 无法解析 VLESS + REALITY 协议**，导入会直接报错。桌面端必须使用基于 **Mihomo（原 Clash Meta）内核** 的客户端（推荐 **Clash Verge Rev**、**Mihomo Party** 或 **FlClash**），并确保内核已更新至较新版本（建议 `Mihomo v1.19.33+`）。

Clash 系客户端一般不能直接把单条 `vless://` 粘贴进远程订阅栏，需要写成一份本地 `.yaml` 配置文件导入。

#### 第 1 步：把 `vless://` 参数对应填入 YAML

从 `sudo kt uri` 输出的链接中找出以下 6 个值：

| `vless://` 链接中的字段 | 对应 YAML 中的字段 | 说明 |
| :--- | :--- | :--- |
| `vless://<UUID>@...` | `uuid` | 你的专属 UUID |
| `@<服务器IP>:<端口>` | `server` / `port` | 服务器公网 IP 与端口（默认 `443`） |
| `sni=...` | `servername` | 伪装域名（默认 `www.microsoft.com`） |
| `pbk=...` | `reality-opts.public-key` | REALITY 公钥 |
| `sid=...` | `reality-opts.short-id` | REALITY Short ID |
| `fp=...` | `client-fingerprint` | 指纹（默认 `chrome`） |

新建一个 **UTF-8 编码** 的文件，命名为 `kuaitun.yaml`（Windows 下注意确认后缀是 `.yaml` 而不是 `.yaml.txt`），复制下面这份经过实战避坑验证的完整模板，并把尖括号 `<...>` 替换为你自己的真实参数：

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
    - https://1.1.1.1/dns-query
    - https://8.8.8.8/dns-query
  nameserver-policy:
    "geosite:cn,private":
      - 223.5.5.5
      - 119.29.29.29
    "+.youtube.com,+.youtu.be,+.ytimg.com,+.googlevideo.com,+.ggpht.com,+.google.com,+.gstatic.com,+.googleapis.com,+.gvt1.com,+.gvt2.com":
      - https://1.1.1.1/dns-query
      - https://8.8.8.8/dns-query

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
  # 屏蔽 UDP 443 (QUIC)，强制浏览器回退到代理链路下更稳定的 TCP (HTTP/2)
  - AND,((NETWORK,UDP),(DST-PORT,443)),REJECT
  - GEOSITE,private,DIRECT
  # 提前锁定 YouTube / Google 及其静态域名走代理，避免被 geosite:cn 中的 @cn 条目截胡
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

#### 第 2 步：在 Clash Verge Rev 中导入并启用

1. 打开 **Clash Verge Rev** → 点击左侧 **订阅** → 点击右上角 **新建**。
2. 将 **类型** 从默认的 `Remote` 切换为 **`Local`**，名称填 `kuaitun`，选择刚刚保存的 `kuaitun.yaml` 并保存。
3. 单击选中刚创建的 `kuaitun` 卡片使其激活。
4. 切到左侧 **代理** → 确认右上角为 **规则（Rule）** → 展开 **`PROXY`** 分组，选中 **`kuaitun`**，点测速确认显示毫秒数（而非 Timeout）。
5. 切到左侧 **首页 / 设置** → 打开 **系统代理** 开关即可正常分流上网。

---

### 3. 这份 YAML 配置最容易踩坑的 6 个注意点（必看！）

1. **必须保留 `support-x25519mlkem768: true`（漏写会直接 Timeout）**：
   从新版 `Xray-core`（`v26.9.8+`）开始，服务端 REALITY 默认要求握手包含后量子密钥份额（`X25519MLKEM768`），而 Mihomo 默认不会主动发送该字段。**如果不加这一行，就会出现“手机小火箭和 v2rayN 完美秒开，唯独 Clash 测速一直 Timeout / 日志报 `REALITY authentication failed`”**。同时请确保 Clash Verge Rev 的 Mihomo 内核已更新到较新版本。
2. **规则顺序绝不能写反（Google / YouTube / 海外域名必须在 `GEOSITE,cn` 之前）**：
   在部分 `geosite.dat` 规则库中，`gstatic.com`、`googleapis.com` 等 Google/YouTube 登录与静态资源域名带有 `@cn` 标记。如果把 `GEOSITE,cn,DIRECT` 排在前面，就会出现 **“切到全局模式秒开 YouTube，切回规则模式就一直转圈或无法登录”** 的现象。
3. **DNS 防污染与 `no-resolve` 不能省**：
    - `GEOIP,CN,DIRECT,no-resolve` 必须带 `no-resolve`，否则命中规则时会先在本地发起 DNS 查询，容易被污染或超时；
    - 开启 `respect-rules: true` 时必须同时配置纯 IP 的 `proxy-server-nameserver`（如 `223.5.5.5`），避免 DNS 与代理规则互相等待造成死循环。
4. **屏蔽 UDP 443（QUIC）显著改善电脑端 YouTube 体验**：
   模板第一条规则 `AND,((NETWORK,UDP),(DST-PORT,443)),REJECT` 用于拦截浏览器的 HTTP/3（QUIC）连接，强制 Chrome / Edge 回退到在代理隧道下更稳定的 TCP（HTTP/2），能有效缓解电脑端看 YouTube 卡顿缓冲的问题；配合 `ipv6: false` 也可避免部分宽带 IPv6 绕路拖慢连接。
5. **事后修改配置要在软件里点「编辑文件」，不要只改桌面原文件**：
   用 `Local` 方式导入时，Clash Verge Rev 会把 `.yaml` 复制一份存进软件内部目录，后续改桌面原文件不会同步生效。正确改法是：**订阅 → 右键配置卡片 → 编辑文件 → 覆写保存**。另外，切勿只粘贴 `proxies:` 而漏掉 `proxy-groups:` 和 `rules:`，否则规则模式下页面不会出现 `PROXY` 分组，所有流量会默认直连。
6. **系统校时、GeoData 缺失与密钥安全**：
    - **系统时间**：REALITY 握手对时间误差敏感，若延迟一直超时，先在 Windows「设置 → 时间和语言 → 日期和时间」点一次 **立即同步**；
    - **缺少 GeoData 报错**：若保存 YAML 时提示找不到 `geosite.dat` / `geoip.dat`，可先临时切 **全局** 模式，在 Clash Verge Rev 设置中点一次 **更新 GeoData**；
    - **凭据保密**：切勿把填好真实 IP、UUID、`public-key`、`short-id` 的 `.yaml` 文件上传到公开 Git 仓库、博客或群聊中。

> **桌面端懒人替代方案**：如果你不想折腾 YAML，Windows 上也可以直接用 **v2rayN**（底层同样是 `Xray-core`），复制 `vless://...` 链接后打开主界面按 **`Ctrl + V`** 即可直接导入使用。

---

## 已安装过旧版：如何升级覆盖？

### Ubuntu 服务端升级

如果你之前已经装过旧版 `kuaitun`，用下面 4 行直接强制同步 GitHub 最新版并重启（避免 `git pull` 报冲突，且不会丢失已生成的节点密钥）：

```bash
cd ~/kuaitun
git fetch --all && git reset --hard origin/main
bash install.sh
sudo kt serve --daemon
```

### 本地电脑升级

进入本地 `kuaitun` 文件夹后覆盖更新：

```bash
cd kuaitun
git fetch --all && git reset --hard origin/main
pip install --upgrade .
```

---

## 如何彻底卸载？

### 卸载 Ubuntu 服务端

在 Ubuntu 虚拟机终端里依次运行下面几行，可彻底停止后台服务、移除全局命令并清理全部配置和文件：

```bash
# 1. 停止并删除 systemd 后台开机自启服务
sudo systemctl disable --now kuaitun
sudo rm -f /etc/systemd/system/kuaitun.service
sudo systemctl daemon-reload

# 2. 删除全局命令
sudo rm -f /usr/local/bin/kuaitun /usr/local/bin/kt

# 3. 删除保存的密钥、配置和项目文件夹
sudo rm -rf /root/.kuaitun
rm -rf ~/.kuaitun ~/kuaitun
```

### 卸载本地电脑客户端

1. 如果 `kt` 正在运行，先按 **`Ctrl + C`** 正常退出（确保电脑系统代理已自动还原）。
2. 卸载命令行工具：
   ```bash
   pip uninstall -y kuaitun
   ```
3. 删除本地保存的节点配置文件夹和项目目录：
    - **Windows（PowerShell）**：
      ```powershell
      Remove-Item -Recurse -Force "$HOME\.kuaitun"
      ```
      *（然后手动把你克隆下来的 `kuaitun` 文件夹删掉即可。）*
    - **macOS / Linux**：
      ```bash
      rm -rf ~/.kuaitun
      ```
      *（然后删掉你克隆下来的 `kuaitun` 文件夹即可。）*

---

## 全部命令速查表

### 本地电脑（客户端）

| 命令 | 说明 |
| :--- | :--- |
| `kt "vless://..."` | 保存节点链接并立即连接（更换服务器时也用这一句） |
| `kt` | 使用已保存节点连接（智能分流 + 自动接管系统代理） |
| `kt -g` | 全局代理模式连接（所有流量都走服务器） |
| `kt --no-proxy` | 仅监听本地 SOCKS5 (`10808`) 与 HTTP (`10809`)，不改系统代理 |
| `kt --socks-port 1080 --http-port 1081` | 自定义本地代理端口 |
| `kt --xray-path 路径/xray.exe` | 手动指定其他版本的本地 `Xray-core` 文件 |
| `kt status` | 查看版本号、内置内核路径、分流库状态与已存节点 |

### Ubuntu 虚拟机（服务端）

> 如果部署时用了 `sudo`，管理服务端时也请加上 `sudo`，这样读写的是同一份 `/root/.kuaitun` 配置。

| 命令 | 说明 |
| :--- | :--- |
| `sudo kt serve --daemon` | 一键初始化密钥、开启 BBR 并启动 `systemd` 后台服务 |
| `sudo kt serve --daemon --port 8443` | 自定义服务端监听端口（默认 `443`） |
| `sudo kt serve --daemon --sni www.apple.com` | 自定义 REALITY 伪装目标域名（默认 `www.microsoft.com`） |
| `sudo kt serve --daemon --reset` | 重新生成 UUID 与密钥（旧链接会立刻失效） |
| `sudo kt uri` | 重新打印 `vless://...` 分享链接 |
| `sudo kt status` | 查看 `systemd` 后台运行状态与当前服务端信息 |
| `sudo kt stop` | 停止后台 `systemd` 服务 |

---

## 新手常见问题排查（FAQ）

**1. Windows 执行完 `pip install .` 后，敲 `kt` 提示“无法识别命令”？**
说明安装 Python 时漏勾了环境变量。重新双击 Python 安装包 → 点 **Modify** → 勾上 **Add Python to environment variables**，完成后重开一个终端窗口即可。也可以临时用 `python -m kuaitun` 代替 `kt`。

**2. 我直接点了窗口右上角的 `×` 强行关掉，现在浏览器打不开任何网页了！**
强行关闭导致程序没来得及还原系统代理，3 秒就能修好：
- **最省事**：重新运行一次 `kt`，等 1 秒钟，再按 **`Ctrl + C`** 正常退出，代理会自动还原。
- **手动（Windows）**：打开 `设置` → `网络和 Internet` → `代理` → `手动设置代理` → 点 `编辑`，把 `使用代理服务器` 关掉并保存。
- **手动（macOS）**：打开 `系统设置` → `网络` → `Wi-Fi` → `详细信息` → `代理`，关掉 `网页代理 (HTTP)` 和 `安全网页代理 (HTTPS)`。

**3. 终端显示 `Connected` 了，但是网页一直转圈打不开？**
九成是因为**云服务器防火墙没放行 `443` 端口**（或你自定义的端口）。请回头核对**第一部分第 1 步**，并在 Ubuntu 终端里敲 `sudo kt status` 确认 `kuaitun.service` 显示为 `(active)`。

**4. 浏览器能上网了，但终端里的 `git`、`curl`、`npm` 还是走不了代理？**
系统代理主要接管浏览器和大部分桌面软件，命令行工具需要设置终端代理环境变量：
- **Windows PowerShell**：`$env:HTTP_PROXY="http://127.0.0.1:10809"; $env:HTTPS_PROXY="http://127.0.0.1:10809"`
- **macOS / Linux**：`export http_proxy=http://127.0.0.1:10809 https_proxy=http://127.0.0.1:10809`

**5. 在 Ubuntu 上 `git clone` 提示 `destination path 'kuaitun' already exists`？**
说明服务器里之前已经下过旧版了。直接照着上面的**「已安装过旧版：如何升级覆盖」**执行即可，或者按**「如何彻底卸载」**清空重装。

**6. 在 Ubuntu 上运行脚本提示 `Permission denied`（权限不足）？**
安装时使用 `bash install.sh` 即可（无需提前 `chmod`）；内置的 `xray` 二进制文件会在启动时由程序自动补全可执行权限。

**7. 手机端 Shadowrocket 正常，但电脑 Clash Verge Rev 导入后一直显示 Timeout？**
重点检查三项：
- `reality-opts` 下是否加上了 **`support-x25519mlkem768: true`**（新版 Xray-core 服务端必需）；
- Clash Verge Rev 的 **Mihomo 内核** 是否已更新至较新版本（不要使用已停更的老版 Clash for Windows）；
- 电脑系统时钟是否准确（Windows 设置中点击一次 **立即同步时间**）。

**8. Clash Verge Rev 切到「全局」能看 YouTube，但切回「规则」就不行？**
重点检查三项：
- 确认是通过左侧 **订阅 → 右键配置 → 编辑文件** 写入了包含 `proxy-groups` 和 `rules` 的完整模板，且在 **代理 → 规则** 页中出现了 `PROXY` 分组并选中了 `kuaitun`；
- 确认 YouTube / Google 域名及 `GEOSITE,geolocation-!cn,PROXY` 排在 **`GEOSITE,cn,DIRECT` 之前**，且 `GEOIP,CN,DIRECT,no-resolve` 带了 `no-resolve`；
- 如果保存时提示缺少地理数据库，先切全局模式在设置中点击 **更新 GeoData**。

---

## 致谢与开源协议

- 底层核心：[XTLS/Xray-core](https://github.com/XTLS/Xray-core)（MPL-2.0）
- 本项目基于 [MIT License](./LICENSE) 开源