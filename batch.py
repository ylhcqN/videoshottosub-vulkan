"""
batch.py — 批量调用 main2.py 处理文件夹中的所有视频文件

用法:
    python batch.py -p /path/to/video/folder
    python batch.py          # 交互模式，手动输入路径
"""

import os
import sys
import argparse
import subprocess
import concurrent.futures

# 支持的视频扩展名
VIDEO_EXTS = {".mp4", ".avi", ".mkv", ".mov", ".flv", ".wmv", ".webm", ".ts", ".m4v", ".mpg", ".mpeg"}


def find_videos(folder: str) -> list[str]:
    """扫描文件夹，返回所有视频文件的绝对路径（按文件名排序）"""
    folder = os.path.abspath(folder)
    videos = []
    for f in os.listdir(folder):
        if os.path.splitext(f)[1].lower() in VIDEO_EXTS:
            videos.append(os.path.join(folder, f))
    videos.sort()
    return videos


def run_main2(video_path: str, python_bin: str, script_dir: str) -> tuple[str, bool]:
    """
    调用 main2.py 处理单个视频。
    返回 (视频文件名, 是否成功)。
    """
    script = os.path.join(script_dir, "main2.py")
    name = os.path.basename(video_path)
    try:
        result = subprocess.run(
            [python_bin, script, "-p", video_path],
            cwd=script_dir,
            timeout=3600,  # 单个视频最长1小时
        )
        return name, result.returncode == 0
    except subprocess.TimeoutExpired:
        print(f"⏰ 超时: {name}")
        return name, False
    except Exception as e:
        print(f"❌ 异常: {name} → {e}")
        return name, False


def main():
    parser = argparse.ArgumentParser(
        description="批量视频处理：扫描文件夹并多线程调用 main2.py",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    parser.add_argument(
        "-p", "--path",
        help="视频文件夹路径（不传则交互输入）",
    )
    parser.add_argument(
        "-w", "--workers",
        type=int,
        default=4,
        help="并发线程数（默认 4）",
    )
    args = parser.parse_args()

    folder = args.path
    if not folder:
        folder = input("📂 请输入视频文件夹路径: ").strip().strip("'\"")

    if not folder or not os.path.isdir(folder):
        print(f"❌ 错误：文件夹不存在 → {folder}")
        sys.exit(1)

    videos = find_videos(folder)
    if not videos:
        print(f"⚠️ 文件夹中未找到视频文件 → {folder}")
        sys.exit(0)

    print(f"🔍 找到 {len(videos)} 个视频文件，使用 {args.workers} 线程并发处理\n")
    for v in videos:
        print(f"   • {os.path.basename(v)}")
    print()

    python_bin = sys.executable
    script_dir = os.path.dirname(os.path.abspath(__file__))

    success = 0
    failed = 0

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {
            pool.submit(run_main2, v, python_bin, script_dir): v
            for v in videos
        }
        for future in concurrent.futures.as_completed(futures):
            name, ok = future.result()
            if ok:
                success += 1
                print(f"✅ 完成: {name}")
            else:
                failed += 1
                print(f"❌ 失败: {name}")

    print(f"\n📊 处理完毕: 成功 {success}, 失败 {failed}, 共 {len(videos)}")


if __name__ == "__main__":
    main()
