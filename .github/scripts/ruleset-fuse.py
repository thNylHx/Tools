#!/usr/bin/env python3
# 规则复制熔断的观察期判定：正文骤降先保留旧版，稳定满观察期才自动接受
# 首次触发记录上游指纹与日期；满观察期且有新增、未知类型为 0、保留不低于下限才接受
# 纯删减、保留过低或含未知类型永不自动接受，只首次警告，等手动处理
# 用法：ruleset-fuse.py --dest 成品 --src 分片 --old-lines 旧正文行数 --state 状态文件
# 输出 key=value：decision=pass|skip|accept，warn=0|1，added/deleted 条数，note 说明

import argparse
import hashlib
import re
import sys
from datetime import date
from pathlib import Path

# 与 Pull-Surge-Rules.yml 清洗步骤的已知类型一致，改那边同步改这里
KNOWN_TYPES = {
    "DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD", "DOMAIN-WILDCARD",
    "IP-CIDR", "IP-CIDR6", "IP-ASN", "GEOIP", "GEOSITE", "PROCESS-NAME",
    "URL-REGEX", "USER-AGENT", "AND", "OR", "NOT", "DEST-PORT", "SRC-IP",
    "SRC-PORT", "IN-PORT", "PROTOCOL", "SUBNET", "RULE-SET", "DOMAIN-SET",
    "SRC-GEOIP", "SRC-IP-ASN", "IN-TYPE", "IN-USER", "IN-NAME",
}

STATE_HEADER = (
    "# 熔断观察期状态：成品路径、触发时上游正文指纹、首次触发日期\n"
    "# 由 Pull-Surge-Rules 自动维护，无条目表示没有文件在观察期，不要手动改\n"
)


def body_lines(path):
    if not path.is_file():
        return []
    lines = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if re.match(r"\s*#", line) or not line.strip():
            continue
        lines.append(line.rstrip("\r"))
    return lines


def read_state(path):
    entries = {}
    if path.is_file():
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            parts = line.split("\t")
            if len(parts) != 3 or line.startswith("#"):
                continue
            dest, digest, first_seen = parts
            try:
                date.fromisoformat(first_seen)
            except ValueError:
                continue
            if re.fullmatch(r"[0-9a-f]{64}", digest):
                entries[dest] = (digest, first_seen)
    return entries


def write_state(path, entries):
    text = STATE_HEADER + "".join(
        f"{dest}\t{digest}\t{first_seen}\n"
        for dest, (digest, first_seen) in sorted(entries.items())
    )
    if not path.is_file() or path.read_text(encoding="utf-8") != text:
        path.write_text(text, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dest", required=True)
    parser.add_argument("--src", required=True)
    parser.add_argument("--old-lines", type=int, required=True)
    parser.add_argument("--state", required=True)
    parser.add_argument("--today", required=True)
    parser.add_argument("--min-keep", type=int, required=True)
    parser.add_argument("--auto-floor", type=int, required=True)
    parser.add_argument("--observe-days", type=int, required=True)
    args = parser.parse_args()

    dest, src, state = Path(args.dest), Path(args.src), Path(args.state)
    today = date.fromisoformat(args.today)
    old_body = body_lines(dest)
    new_body = body_lines(src)
    old_lines = args.old_lines
    new_lines = len(new_body)
    added = len(set(new_body) - set(old_body))
    deleted = len(set(old_body) - set(new_body))
    entries = read_state(state)

    def emit(decision, warn, note):
        write_state(state, entries)
        print(f"decision={decision}")
        print(f"warn={warn}")
        print(f"added={added}")
        print(f"deleted={deleted}")
        print(f"note={note}")

    # 没触发熔断（新成品、旧行数未知或保留够比例）：正常复制，清掉观察记录
    if (
        args.min_keep <= 0
        or old_lines <= 0
        or not dest.is_file()
        or new_lines * 100 >= old_lines * args.min_keep
    ):
        entries.pop(args.dest, None)
        emit("pass", 0, "")
        return

    digest = hashlib.sha256(
        ("\n".join(new_body) + "\n" if new_body else "").encode()
    ).hexdigest()
    unknown = sum(
        1 for line in new_body if line.split(",", 1)[0] not in KNOWN_TYPES
    )
    reasons = []
    if added == 0:
        reasons.append("纯删减不自动接受，需手动处理")
    if new_lines * 100 < old_lines * args.auto_floor:
        reasons.append(f"保留比例低于 {args.auto_floor}%，不自动接受，需手动处理")
    if unknown:
        reasons.append(f"含未知类型 {unknown} 行，不自动接受，需手动处理")

    entry = entries.get(args.dest)
    same = entry is not None and entry[0] == digest
    if same and not reasons:
        waited = (today - date.fromisoformat(entry[1])).days
        if waited >= args.observe_days:
            entries.pop(args.dest, None)
            emit(
                "accept",
                1,
                f"正文行数从 {old_lines} 骤降至 {new_lines}，"
                f"新增 {added} / 删除 {deleted}，观察期满自动接受新版",
            )
            return

    warn = 0 if same else 1
    if not same:
        entries[args.dest] = (digest, args.today)
    tail = "；".join(reasons) if reasons else "观察期满 3 天自动接受"
    emit(
        "skip",
        warn,
        f"正文行数从 {old_lines} 骤降至 {new_lines}（低于 {args.min_keep}%），"
        f"新增 {added} / 删除 {deleted}，{tail}，已保留旧版并跳过复制",
    )


if __name__ == "__main__":
    sys.exit(main())
