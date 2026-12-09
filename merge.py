#!/usr/bin/env python3
"""Chain a residential (home-broadband) exit behind an airport node.

Reads an airport subscription (a Clash/Mihomo YAML with a `proxies:` list)
plus a small home-exits file describing your own residential exits, and
writes a complete Clash Meta config where each home exit becomes an
explicitly named chained node:

    your device -> airport node (front, dialer-proxy) -> home exit -> internet

The final exit IP is the residential one; the airport node only carries
the traffic to it. All original airport nodes keep their own exit, so if
the household goes offline you still have the plain nodes to fall back on.

Usage:
    python3 merge.py --airport airport.yaml --home home-exits.yaml --out clash-meta.yaml
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit("PyYAML is required:  pip install pyyaml")

# Domains routed to the first home chain by default (AI services are the
# usual reason people want a clean residential exit). Override or disable
# with --ai-route / --no-ai-route.
DEFAULT_AI_DOMAINS = [
    "openai.com",
    "chatgpt.com",
    "anthropic.com",
    "claude.ai",
    "gemini.google.com",
    "aistudio.google.com",
    "generativelanguage.googleapis.com",
    "perplexity.ai",
]


def load_yaml(path: Path) -> dict:
    with path.open(encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a YAML mapping at the top level")
    return data


def build(airport: dict, home: dict, ai_route: str | None) -> dict:
    airport_proxies = airport.get("proxies")
    if not airport_proxies or not isinstance(airport_proxies, list):
        raise ValueError("airport file: no `proxies:` list found")
    airport_names = [p.get("name") for p in airport_proxies]
    if len(set(airport_names)) != len(airport_names):
        raise ValueError("airport file: duplicate proxy names")

    exits = home.get("home_exits")
    if not exits or not isinstance(exits, list):
        raise ValueError("home file: no `home_exits:` list found")

    chains: list[dict] = []
    for entry in exits:
        name = entry.get("name")
        front = entry.get("front")
        proxy = entry.get("proxy")
        if not name or not front or not isinstance(proxy, dict):
            raise ValueError(
                "each home exit needs `name`, `front` and a `proxy:` mapping; "
                f"got: {entry!r}"
            )
        if front not in airport_names:
            raise ValueError(
                f"home exit {name!r}: front node {front!r} is not in the "
                f"airport proxies. Available: {', '.join(map(str, airport_names))}"
            )
        if name in airport_names or name in [c["name"] for c in chains]:
            raise ValueError(f"home exit name {name!r} collides with an existing node")

        chain = {"name": name, **proxy, "dialer-proxy": front}
        chains.append(chain)

    chain_names = [c["name"] for c in chains]

    rules: list[str] = []
    if ai_route is not None:
        target = chain_names[0] if ai_route == "" else ai_route
        if target not in chain_names:
            raise ValueError(
                f"--ai-route {target!r} is not one of the home chains: {chain_names}"
            )
        domains = home.get("ai_domains", DEFAULT_AI_DOMAINS)
        rules += [f"DOMAIN-SUFFIX,{d},{target}" for d in domains]
    rules.append("MATCH,PROXY")

    return {
        "mixed-port": 7890,
        "allow-lan": False,
        "mode": "rule",
        "log-level": "info",
        # Home chains first so they are easy to find and select; the name
        # itself says which exit you get. No nested groups.
        "proxies": chains + airport_proxies,
        "proxy-groups": [
            {
                "name": "PROXY",
                "type": "select",
                "proxies": chain_names + airport_names + ["DIRECT"],
            }
        ],
        "rules": rules,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--airport", required=True, help="airport Clash YAML (with proxies:)")
    parser.add_argument("--home", required=True, help="home-exits YAML (see examples/)")
    parser.add_argument("--out", required=True, help="output Clash Meta config path")
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--ai-route",
        nargs="?",
        const="",
        default="",
        metavar="CHAIN",
        help="route AI domains to this home chain (default: the first chain)",
    )
    group.add_argument(
        "--no-ai-route", action="store_true", help="do not add AI domain rules"
    )
    args = parser.parse_args(argv)

    try:
        config = build(
            load_yaml(Path(args.airport)),
            load_yaml(Path(args.home)),
            None if args.no_ai_route else args.ai_route,
        )
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    out = Path(args.out)
    with out.open("w", encoding="utf-8") as fh:
        yaml.safe_dump(config, fh, allow_unicode=True, sort_keys=False)

    chains = [p["name"] for p in config["proxies"] if "dialer-proxy" in p]
    print(f"wrote {out}: {len(config['proxies'])} proxies, home chains:")
    for name in chains:
        print(f"  - {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
