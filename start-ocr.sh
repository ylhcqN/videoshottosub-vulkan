#!/usr/bin/env bash
# 启动 lw.PPOCR.Vulkan HTTP 服务（OCR 引擎）。
# 无论从哪个目录调用，都会先切换到脚本所在目录，再启动服务。
set -euo pipefail

# 定位脚本自身所在目录（而非运行时的当前目录）
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [ ! -x ./core/lw-ppocr-vulkan-http-service ]; then
    echo "错误：未找到 ./core/lw-ppocr-vulkan-http-service" >&2
    echo "请先下载 lw.PPOCR.Vulkan 部署包并解压为项目根目录下的 core/ 目录（见 README）。" >&2
    exit 1
fi

if [ ! -f ./lwvk-http-service.json ]; then
    echo "错误：未找到 ./lwvk-http-service.json（服务配置）" >&2
    exit 1
fi

export LD_LIBRARY_PATH="$SCRIPT_DIR/core${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
exec ./core/lw-ppocr-vulkan-http-service --config ./lwvk-http-service.json
