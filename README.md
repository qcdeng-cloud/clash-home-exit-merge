# clash-home-exit-merge

Chain a residential (home-broadband) exit behind a cheap airport node, so a
cheap subscription route gives you a clean residential exit IP.

把家宽出口叠加在便宜的机场节点后面：经机场送达，最终出口是纯净的家宽 IP。

![Routing diagram](assets/routing-diagram.png)

## Why

Airport nodes are fast and cheap, but their exit IPs are datacenter IPs —
exactly what AI services and risk-control systems flag. A residential exit
has a clean IP, but reaching it directly from some networks is slow or
blocked. Chaining solves both: the airport node carries the traffic, the
residential exit decides the identity websites see.

In Clash Meta / Mihomo this is one field: `dialer-proxy`. This tool takes
your airport subscription plus your own residential exits (any HTTPS or
SOCKS5 proxy — URnetwork's hosted proxy is one example) and generates a
complete, ready-to-import config.

## Design choices

- **Explicit named chains, no nested groups.** Each home chain is a normal
  node whose name says what exit you get, e.g.
  `🇺🇸 US Home Exit (via US Front 01)`. Some clients make nested groups
  painful to navigate; a name never lies.
- **Only the chains you pick.** Every original airport node keeps its own
  exit. Binding a whole country to one household means one household going
  offline takes the whole country down — don't.
- **Home chains first** in the node list, one simple `PROXY` select group.
- **AI domains routed to the home chain by default** (OpenAI, Anthropic,
  Gemini, …), everything else follows your selected node. Turn it off with
  `--no-ai-route`, or point it at a specific chain with `--ai-route`.
- **A complete config**, not just `proxies:` — ports, group and rules
  included, because a proxies-only file shows no nodes in some clients.

## Quick start

```bash
pip install pyyaml

# 1. Save your airport subscription as airport.yaml
#    (any Clash YAML with a proxies: list works)
# 2. Describe your residential exits (see examples/home-exits.yaml)
cp examples/home-exits.yaml home-exits.yaml   # then edit in your real values

# 3. Merge
python3 merge.py --airport airport.yaml --home home-exits.yaml --out clash-meta.yaml

# 4. Import clash-meta.yaml into your Clash Meta client
```

Try it with the fictional examples first:

```bash
python3 merge.py --airport examples/airport.yaml \
                 --home examples/home-exits.yaml \
                 --out examples/output.yaml
```

## Home-exit format

```yaml
home_exits:
  - name: "🇺🇸 US Home Exit (via US Front 01)"   # node name in your client
    front: "US Front 01"                          # an airport node name
    proxy:                                        # any Mihomo proxy mapping
      type: http                                  # HTTPS proxy = http + tls
      server: your-instance-token.example.com
      port: 7173
      tls: true
      servername: your-instance-token.example.com
      skip-cert-verify: true
```

Notes:

- For URnetwork-style HTTPS endpoints, `tls: true` is required and there is
  **no username/password** — the token subdomain (sent as SNI) identifies
  the instance. Guides that say `tls: false` are wrong for this endpoint.
- SOCKS5 exits work the same way (`type: socks5`, with credentials if any).
- The front node must be able to reach the home endpoint's host and port.
  If the chain has no speed, test the front node and the home exit
  separately before blaming the merge.
- Chain speed is capped by the household uplink. Residential exits are for
  identity, not bandwidth.
- When your airport subscription changes node names, re-run the merge.

## Safety

Your real subscription, node credentials and residential endpoints must
never be committed to a public repo. `.gitignore` already excludes
`airport.yaml`, `home-exits.yaml` and `clash-meta.yaml`; every value in
`examples/` is fictional.

## Tests

```bash
python3 -m unittest discover -s tests
```

---

## 中文说明

### 这是什么

机场节点便宜、快，但出口是机房 IP，正是 AI 网站和风控系统最爱标记的那种。
家宽出口 IP 干净，但直连未必通、未必快。把两者叠起来：机场负责把流量
送到家宽出口，最终出口身份由家宽 IP 决定。

Clash Meta / Mihomo 里这就是一个字段：`dialer-proxy`。本工具把你的机场
订阅和你自己的家宽出口（任意 HTTPS / SOCKS5 代理，URnetwork 托管代理是
其中一种）合并成一份可直接导入的完整配置。

### 设计取舍

- **显式命名链路，不用嵌套分组。** 每条家宽链就是一个普通节点，名字里
  写清出口，如 `🇺🇸 US Home Exit (via US Front 01)`，一眼看懂选的是什么。
- **只叠加你选中的链路。** 其余机场节点保持原出口。把一个国家的节点全
  绑到一户家宽上，户主一下线全军覆没——不要这么干。
- **家宽链排在节点列表最前面**，只有一个简单的 `PROXY` 选择组。
- **AI 域名默认走家宽链**（OpenAI、Anthropic、Gemini 等），其余流量跟随
  你选中的节点。`--no-ai-route` 可关闭，`--ai-route` 可指定走哪条链。
- **输出完整配置**（端口、分组、规则齐全），不是只有 `proxies:` 的半成品。

### 快速开始

```bash
pip install pyyaml

# 1. 把机场订阅存为 airport.yaml（带 proxies: 列表的 Clash YAML 即可）
# 2. 照 examples/home-exits.yaml 写你自己的家宽出口
cp examples/home-exits.yaml home-exits.yaml   # 然后改成你的真实值

# 3. 合并
python3 merge.py --airport airport.yaml --home home-exits.yaml --out clash-meta.yaml

# 4. 把 clash-meta.yaml 导入 Clash Meta 客户端
```

### 注意事项

- URnetwork 这类 HTTPS 端点必须 `tls: true`，且**没有用户名/密码**——
  token 子域名（通过 SNI 发送）就是实例身份。写 `tls: false` 的攻略是错的。
- SOCKS5 家宽出口同理（`type: socks5`，有账密就填）。
- 前置节点必须能连通家宽端点的域名和端口。链路没速度时，先分别测前置
  节点和家宽出口，再怀疑合并。
- 链路速度上限是户主的上行带宽。家宽出口买的是身份，不是带宽。
- 机场订阅换了节点名，重新跑一次合并即可。

### 安全

真实订阅、节点凭证、家宽端点绝不能进公开仓库。`.gitignore` 已排除
`airport.yaml`、`home-exits.yaml`、`clash-meta.yaml`；`examples/` 里
全是虚构数据。

## License

MIT
