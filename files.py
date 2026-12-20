import os

from lwvk_client import OcrClient, OcrError


def get_jpg_abs_path_list(folder: str) -> list[str]:
    """
    获取指定目录下所有jpg文件的绝对路径列表，并按文件名排序
    :param folder: 目标文件夹路径
    :return: 包含jpg绝对路径的list
    """
    path_list = []
    abs_folder = os.path.abspath(folder)

    for filename in os.listdir(abs_folder):
        if filename.lower().endswith(".jpg"):
            full_path = os.path.join(abs_folder, filename)
            path_list.append(full_path)

    # 按文件名排序，保证 frame_0001 ~ frame_0055 顺序
    path_list.sort()
    return path_list


def toocr(target_dir, video_dir, name, client: OcrClient | None = None):
    """对抽帧目录里的 jpg 逐张做 OCR，结果写到 {video_dir}/{name}.txt。

    OCR 由 lw.PPOCR.Vulkan 的 HTTP 服务完成，服务需用户手动拉起。
    输出格式与旧版保持一致：每行是同一帧内所有识别文本的空格拼接。
    """
    jpg_paths = get_jpg_abs_path_list(target_dir)
    ocr_file = os.path.join(video_dir, f"{name}.txt")

    # 复用传入的 client，否则新建一个（每个进程一个 client 即可，内部连接无状态）
    if client is None:
        client = OcrClient()

    # 先探测服务，未就绪立即给出手动启动提示，避免逐张失败
    client.health()

    written = 0
    with open(ocr_file, "w", encoding="utf-8") as f:
        for p in jpg_paths:
            try:
                texts = client.ocr_image(p)
            except OcrError as exc:
                print(f"⚠️ OCR 失败，跳过该帧 {os.path.basename(p)}: {exc}")
                continue
            if texts:
                f.write(" ".join(texts) + "\n")
                written += 1

    print(f"OCR结果已保存: {ocr_file}（{written}/{len(jpg_paths)} 帧有文字）")
    return ocr_file


# ============ 使用示例 ============
if __name__ == "__main__":
    target_dir = "/home/ylhcq/下载/lwy_frames"
    jpg_paths = get_jpg_abs_path_list(target_dir)
    toocr(target_dir, "/home/ylhcq/下载", "ocr")
