#!/usr/bin/env bash
# 把 xingjiu29 的 15 个 Loon 插件经本地 Script-Hub beta 转成 Surge 模块
# 用法：先起 Script-Hub beta 服务，再运行本脚本；OUTPUT_DIR 可覆盖输出目录
# 退出码：0 全部成功，2 部分失败（成功的已落盘），1 全部失败

set -uo pipefail

SCRIPT_HUB_URL="${SCRIPT_HUB_URL:-http://127.0.0.1:9101}"
OUTPUT_DIR="${OUTPUT_DIR:-Surge/xingjiu29}"

# 输出文件名 => 源插件地址（肯德基无扩展名、航旅纵横文件名小写）
declare -A sources=(
    ["3HK.sgmodule"]="https://raw.githubusercontent.com/xingjiu29/3HK/main/3HK.plugin"
    ["Damai.sgmodule"]="https://raw.githubusercontent.com/xingjiu29/Damai/main/Damai.plugin"
    ["Dianping.sgmodule"]="https://raw.githubusercontent.com/xingjiu29/Dianping/main/Dianping.plugin"
    ["Fliggy.sgmodule"]="https://raw.githubusercontent.com/xingjiu29/Fliggy/main/Fliggy.plugin"
    ["Freshippo.sgmodule"]="https://raw.githubusercontent.com/xingjiu29/Freshippo/main/Freshippo.plugin"
    ["Haidilao.sgmodule"]="https://raw.githubusercontent.com/xingjiu29/Haidilao/main/Haidilao.plugin"
    ["KFC.sgmodule"]="https://raw.githubusercontent.com/xingjiu29/KFC/main/KFC"
    ["Meruki.sgmodule"]="https://raw.githubusercontent.com/xingjiu29/Meruki/main/Meruki.plugin"
    ["Paijitang.sgmodule"]="https://raw.githubusercontent.com/xingjiu29/Paijitang/main/Paijitang.plugin"
    ["Poizon.sgmodule"]="https://raw.githubusercontent.com/xingjiu29/Poizon/main/Poizon.plugin"
    ["SamsClub.sgmodule"]="https://raw.githubusercontent.com/xingjiu29/SamsClub/main/SamsClub.plugin"
    ["Taobao.sgmodule"]="https://raw.githubusercontent.com/xingjiu29/Taobao/main/Taobao.plugin"
    ["Tmall.sgmodule"]="https://raw.githubusercontent.com/xingjiu29/Tmall/main/Tmall.plugin"
    ["Umetrip.sgmodule"]="https://raw.githubusercontent.com/xingjiu29/Umetrip/main/umetrip.plugin"
    ["foodpanda.sgmodule"]="https://raw.githubusercontent.com/xingjiu29/foodpanda/main/foodpanda.plugin"
)

mkdir -p "$OUTPUT_DIR"
workdir="$(mktemp -d)"
trap 'rm -rf "$workdir"' EXIT

ok=0
fail=0
changed=0
added_names=()
updated_names=()
deleted_names=()
failed_names=()
for name in "${!sources[@]}"; do
    src="${sources[$name]}"
    dest="$OUTPUT_DIR/$name"
    tmp="$workdir/$name"
    url="${SCRIPT_HUB_URL}/file/_start_/${src}/_end_/${name}?type=loon-plugin&target=surge-module"

    if ! curl -fsS --connect-timeout 15 --max-time 90 \
            --retry 2 --retry-delay 3 --retry-all-errors \
            -o "$tmp" "$url"; then
        if [[ "$(curl -s -o /dev/null -w '%{http_code}' --max-time 30 "$src")" == "404" ]]; then
            echo "${name} 上游已删除，删本地文件"
            rm -f "$dest"
            deleted_names+=("$name")
            ok=$((ok + 1))
        else
            echo "::warning::${name} 转换请求失败，保留旧版"
            fail=$((fail + 1))
            failed_names+=("$name")
        fi
        continue
    fi

    # 校验：有名称、有 section、大小没骤降，拦错误页和残缺产物
    if ! grep -q '^#!name=' "$tmp" \
        || ! grep -qE '^\[(Rule|URL Rewrite|Header Rewrite|Body Rewrite|Map Local|Script|MITM|Panel|General|Host)\]' "$tmp"; then
        if [[ "$(curl -s -o /dev/null -w '%{http_code}' --max-time 30 "$src")" == "404" ]]; then
            echo "${name} 上游已删除，删本地文件"
            rm -f "$dest"
            deleted_names+=("$name")
            ok=$((ok + 1))
        else
            echo "::warning::${name} 转换结果校验失败，保留旧版"
            fail=$((fail + 1))
            failed_names+=("$name")
        fi
        continue
    fi
    if [[ -f "$dest" ]]; then
        old_size="$(stat -c %s "$dest")"
        new_size="$(stat -c %s "$tmp")"
        if (( old_size > 0 && new_size * 2 < old_size )); then
            echo "::warning::${name} 大小从 ${old_size} 骤降至 ${new_size} 字节，保留旧版"
            fail=$((fail + 1))
            failed_names+=("$name")
            continue
        fi
    fi

    if [[ -f "$dest" ]] && cmp -s "$tmp" "$dest"; then
        echo "${name} 无变化"
    elif [[ -f "$dest" ]]; then
        mv -f "$tmp" "$dest"
        echo "${name} 已更新"
        changed=$((changed + 1))
        updated_names+=("$name")
    else
        mv -f "$tmp" "$dest"
        echo "${name} 已新增"
        changed=$((changed + 1))
        added_names+=("$name")
    fi
    ok=$((ok + 1))
done

total="${#sources[@]}"
echo "转换完成：成功 ${ok}/${total}，新增 ${#added_names[@]}，更新 ${#updated_names[@]}，删除 ${#deleted_names[@]}，失败 ${fail}"

# 在 Actions 里把统计写成步骤输出，供 Telegram 通知用
if [[ -n "${GITHUB_OUTPUT:-}" ]]; then
    {
        echo "ok=${ok}"
        echo "failures=${fail}"
        echo "added_count=${#added_names[@]}"
        echo "updated_count=${#updated_names[@]}"
        echo "deleted_count=${#deleted_names[@]}"
        echo "changed_count=${changed}"
        echo 'added_files<<__ADDED_EOF__'
        printf '%s\n' "${added_names[@]:-}"
        echo '__ADDED_EOF__'
        echo 'updated_files<<__UPDATED_EOF__'
        printf '%s\n' "${updated_names[@]:-}"
        echo '__UPDATED_EOF__'
        echo 'deleted_files<<__DELETED_EOF__'
        printf '%s\n' "${deleted_names[@]:-}"
        echo '__DELETED_EOF__'
        echo 'failed_files<<__FAILED_EOF__'
        printf '%s\n' "${failed_names[@]:-}"
        echo '__FAILED_EOF__'
    } >> "$GITHUB_OUTPUT"
fi

if (( ok == 0 )); then
    exit 1
fi
if (( fail > 0 )); then
    exit 2
fi
exit 0
