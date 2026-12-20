"""lw.PPOCR.Vulkan HTTP 客户端（只用标准库）。

服务由用户手动拉起，本模块不负责启动/停止服务。
服务不可用时抛出 OcrError，并给出手动启动命令提示。

用法：
    from lwvk_client import OcrClient, OcrError
    client = OcrClient()                 # 默认 http://127.0.0.1:8787
    texts = client.ocr_image("frame.jpg")  # -> list[str]，按阅读顺序
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

DEFAULT_BASE_URL = "http://127.0.0.1:8787"


def start_hint(proj: str) -> str:
    """按操作系统给出服务手动启动命令（脚本不负责启动服务）。"""
    if os.name == "nt":  # Windows：用包内 .bat，无需 LD_LIBRARY_PATH
        lines = [
            f"  cd /d {proj}",
            "  .\\core\\run-http-service.bat",
        ]
    else:  # Linux/macOS：需把 core 目录加入动态库搜索路径
        lines = [
            f"  cd {proj}",
            "  LD_LIBRARY_PATH=\"$PWD/core:$LD_LIBRARY_PATH\" \\",
            "    ./core/lw-ppocr-vulkan-http-service --config ./lwvk-http-service.json",
        ]
    return (
        "OCR 服务未就绪。请先在另一个终端手动启动：\n"
        + "\n".join(lines)
        + "\n然后访问 http://127.0.0.1:8787/health 确认返回 "
        + '{"status":"ready"}。'
    )


class OcrError(RuntimeError):
    """OCR 服务不可用或请求失败。"""


class OcrClient:
    def __init__(
        self,
        base_url: str | None = None,
        *,
        api_key: str | None = None,
        timeout: float = 60.0,
        retries: int = 3,
        retry_backoff: float = 1.0,
    ) -> None:
        self.base_url = (base_url or os.environ.get("LWVK_URL") or DEFAULT_BASE_URL).rstrip("/")
        self.api_key = api_key if api_key is not None else os.environ.get("LWVK_API_KEY") or None
        self.timeout = timeout
        self.retries = retries
        self.retry_backoff = retry_backoff
        self._project_dir = str(Path(__file__).resolve().parent)

    def _headers(self, content_type: str = "application/octet-stream") -> dict[str, str]:
        headers = {"Content-Type": content_type}
        if self.api_key:
            headers["X-API-Key"] = self.api_key
        return headers

    def health(self) -> dict:
        """探测服务健康状态；不可用抛 OcrError（带手动启动提示）。"""
        req = urllib.request.Request(f"{self.base_url}/health", headers=self._headers())
        try:
            with urllib.request.urlopen(req, timeout=5.0) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, OSError) as exc:
            raise OcrError(start_hint(self._project_dir)) from exc
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise OcrError(f"服务响应不是合法 JSON: {exc}") from exc

    def _post(self, endpoint: str, body: bytes, content_type: str) -> dict:
        req = urllib.request.Request(
            f"{self.base_url}{endpoint}",
            data=body,
            headers=self._headers(content_type),
            method="POST",
        )
        last: Exception | None = None
        for attempt in range(1, self.retries + 1):
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    return json.loads(resp.read().decode("utf-8"))
            except urllib.error.HTTPError as exc:
                # 429 排队满 / 503 等待超时：服务忙，有限重试 + 退避；
                # 其余 4xx/5xx 直接报错（不解析 error 文本，按 error_code 判断）。
                if exc.code in (429, 503) and attempt < self.retries:
                    time.sleep(self.retry_backoff * attempt)
                    last = exc
                    continue
                detail = ""
                try:
                    payload = json.loads(exc.read().decode("utf-8"))
                    detail = f" error_code={payload.get('error_code')}"
                except Exception:
                    pass
                raise OcrError(f"OCR 请求失败 HTTP {exc.code}{detail}") from exc
            except (urllib.error.URLError, OSError) as exc:
                # 连接被拒/服务中断：首次给启动提示，重试阶段记录后继续
                if attempt == 1:
                    last = OcrError(start_hint(self._project_dir))
                else:
                    last = exc
                if attempt < self.retries:
                    time.sleep(self.retry_backoff * attempt)
                    continue
            except (json.JSONDecodeError, UnicodeDecodeError) as exc:
                raise OcrError(f"服务响应不是合法 JSON: {exc}") from exc
        raise OcrError(f"OCR 请求重试 {self.retries} 次仍失败: {last}")

    def ocr_bytes(self, image_bytes: bytes) -> list[str]:
        """对一张图片做整图 OCR，返回按阅读顺序的文字列表。"""
        data = self._post("/api/ocr", image_bytes, "application/octet-stream")
        if not data.get("ok"):
            raise OcrError(f"OCR 返回 ok=false: {data.get('request_id')}")
        items = data.get("result", {}).get("items", [])
        return [str(item.get("text", "")) for item in items]

    def ocr_image(self, path: str | Path) -> list[str]:
        """读取图片文件并做整图 OCR。"""
        p = Path(path)
        if not p.is_file():
            raise OcrError(f"图片不存在: {p}")
        return self.ocr_bytes(p.read_bytes())


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="测试 lw.PPOCR.Vulkan HTTP 客户端")
    ap.add_argument("image", nargs="?", help="图片路径；省略则只做健康检查")
    ap.add_argument("--url", default=None, help="服务地址，默认 http://127.0.0.1:8787")
    args = ap.parse_args()

    client = OcrClient(args.url)
    try:
        if args.image:
            for line in client.ocr_image(args.image):
                print(line)
        else:
            print(json.dumps(client.health(), ensure_ascii=False, indent=2))
    except OcrError as exc:
        print(f"[错误] {exc}")
        raise SystemExit(1)
