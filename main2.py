#从视频每一秒提取1帧
import os
import subprocess
import argparse
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageDraw
import tempfile
import math
from files import toocr


class CropSelector:
    """可视化裁剪区域选择器"""
    
    def __init__(self, parent, frame_image, frame_width, frame_height, video_path, current_time=0, duration=0):
        self.parent = parent
        self.frame_width = frame_width
        self.frame_height = frame_height
        self.video_path = video_path
        self.current_time = current_time
        self.video_duration = duration
        self.jump_seconds = 3  # 前后跳转秒数
        
        # 显示比例 (缩放以适应窗口，最大化显示)
        # 获取屏幕尺寸用于计算最佳显示大小
        screen_w = parent.winfo_screenwidth() * 0.85
        screen_h = parent.winfo_screenheight() * 0.7
        self.display_scale = min(screen_w / frame_width, screen_h / frame_height, 1.0)
        self.display_width = int(frame_width * self.display_scale)
        self.display_height = int(frame_height * self.display_scale)
        
        # 最小间距 (像素) - 降低到3%以便精细调整
        self.min_gap = max(int(self.display_height * 0.03), 8)  # 至少8像素
        
        # 裁剪区域 (像素坐标)
        self.top_y = int(self.display_height * 0.35)    # 默认上方边界 35%
        self.bottom_y = int(self.display_height * 0.65)  # 默认下方边界 65%
        
        # 拖拽状态
        self.dragging = None  # 'top', 'bottom', or None
        self.drag_offset = 0
        
        # 保存原始图像用于显示
        self.original_image = frame_image.copy()
        self.display_image = self.original_image.resize(
            (self.display_width, self.display_height), 
            Image.Resampling.LANCZOS
        )
        
        # 创建临时PNG文件用于tkinter显示
        self.temp_png = tempfile.NamedTemporaryFile(suffix='.png', delete=False)
        self.temp_png.close()
        self.display_image.save(self.temp_png.name, 'PNG')
        
        self.setup_ui()
        self.update_display()
    
    def setup_ui(self):
        """设置界面"""
        # 主容器
        main_frame = tk.Frame(self.parent, bg='#2b2b2b')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 画布容器
        canvas_frame = tk.Frame(main_frame, bg='#2b2b2b')
        canvas_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # 画布
        self.canvas = tk.Canvas(
            canvas_frame, 
            width=self.display_width, 
            height=self.display_height,
            bg='#000000',
            highlightthickness=0
        )
        self.canvas.pack()
        
        # 绑定鼠标事件
        self.canvas.bind('<ButtonPress-1>', self.on_press)
        self.canvas.bind('<B1-Motion>', self.on_drag)
        self.canvas.bind('<ButtonRelease-1>', self.on_release)
        
        # 底部控制栏
        control_frame = tk.Frame(main_frame, bg='#3d3d3d', relief=tk.RAISED, bd=1)
        control_frame.pack(fill=tk.X, pady=(5, 0))
        
        # 起始百分比
        self.top_label = tk.Label(
            control_frame, 
            text=f"起始：{self.get_top_percent():.1f}%",
            font=('Arial', 12),
            fg='white',
            bg='#3d3d3d',
            padx=15
        )
        self.top_label.pack(side=tk.LEFT, padx=10)
        
        # 结束百分比
        self.bottom_label = tk.Label(
            control_frame,
            text=f"结束：{self.get_bottom_percent():.1f}%",
            font=('Arial', 12),
            fg='white',
            bg='#3d3d3d',
            padx=15
        )
        self.bottom_label.pack(side=tk.LEFT, padx=10)
        
        # 确定按钮
        self.ok_button = tk.Button(
            control_frame,
            text="[确定]",
            font=('Arial', 12, 'bold'),
            fg='white',
            bg='#4CAF50',
            activebackground='#45a049',
            relief=tk.RAISED,
            bd=2,
            padx=20,
            command=self.on_confirm
        )
        self.ok_button.pack(side=tk.RIGHT, padx=20)
        
        # 提示信息
        hint_label = tk.Label(
            control_frame,
            text="← 拖动上下边界调整裁剪区域 →",
            font=('Arial', 10),
            fg='#aaaaaa',
            bg='#3d3d3d'
        )
        hint_label.pack(side=tk.LEFT, padx=20)
        
        # 时间导航按钮
        nav_frame = tk.Frame(main_frame, bg='#2b2b2b')
        nav_frame.pack(fill=tk.X, pady=(5, 0))
        
        # 当前时间显示
        self.time_label = tk.Label(
            nav_frame,
            text=self._format_time(self.current_time),
            font=('Arial', 11),
            fg='white',
            bg='#3d3d3d',
            padx=10
        )
        self.time_label.pack(side=tk.LEFT, padx=5)
        
        # 向前3秒按钮
        self.back_button = tk.Button(
            nav_frame,
            text=f"◀ 向前{self.jump_seconds}秒",
            font=('Arial', 10),
            fg='white',
            bg='#2196F3',
            activebackground='#1976D2',
            relief=tk.RAISED,
            bd=1,
            padx=10,
            command=lambda: self.jump_time(-self.jump_seconds)
        )
        self.back_button.pack(side=tk.LEFT, padx=10)
        
        # 向后3秒按钮
        self.forward_button = tk.Button(
            nav_frame,
            text=f"向后{self.jump_seconds}秒 ▶",
            font=('Arial', 10),
            fg='white',
            bg='#2196F3',
            activebackground='#1976D2',
            relief=tk.RAISED,
            bd=1,
            padx=10,
            command=lambda: self.jump_time(self.jump_seconds)
        )
        self.forward_button.pack(side=tk.LEFT, padx=10)
        
        # 提示信息
        nav_hint = tk.Label(
            nav_frame,
            text=f"提示：如果目标元素未出现，可点击按钮前后跳转 {self.jump_seconds} 秒",
            font=('Arial', 9),
            fg='#888888',
            bg='#2b2b2b'
        )
        nav_hint.pack(side=tk.LEFT, padx=20)
    
    def get_top_percent(self):
        """获取上边界百分比"""
        return (self.top_y / self.display_height) * 100
    
    def get_bottom_percent(self):
        """获取下边界百分比"""
        return (self.bottom_y / self.display_height) * 100
    
    def __del__(self):
        """清理临时文件"""
        if hasattr(self, 'temp_png') and os.path.exists(self.temp_png.name):
            try:
                os.unlink(self.temp_png.name)
            except:
                pass
    
    def update_display(self):
        """更新画布显示"""
        self.canvas.delete('all')
        
        # 绘制背景图像
        self.photo = tk.PhotoImage(file=self.temp_png.name)
        self.canvas.create_image(0, 0, anchor=tk.NW, image=self.photo)
        
        # 绘制上方灰色遮罩 (半透明效果通过矩形叠加实现)
        self.canvas.create_rectangle(
            0, 0, self.display_width, self.top_y,
            fill='#808080', outline='', stipple='gray50'
        )
        
        # 绘制下方灰色遮罩
        self.canvas.create_rectangle(
            0, self.bottom_y, self.display_width, self.display_height,
            fill='#808080', outline='', stipple='gray50'
        )
        
        # 绘制上边界线 (可拖动)
        self.canvas.create_line(
            0, self.top_y, self.display_width, self.top_y,
            fill='#FF6B6B', width=3, tags='top_line'
        )
        # 上边界拖动手柄
        self.canvas.create_rectangle(
            self.display_width // 2 - 30, self.top_y - 5,
            self.display_width // 2 + 30, self.top_y + 5,
            fill='#FF6B6B', outline='white', width=1, tags='top_handle'
        )
        
        # 绘制下边界线 (可拖动)
        self.canvas.create_line(
            0, self.bottom_y, self.display_width, self.bottom_y,
            fill='#4ECDC4', width=3, tags='bottom_line'
        )
        # 下边界拖动手柄
        self.canvas.create_rectangle(
            self.display_width // 2 - 30, self.bottom_y - 5,
            self.display_width // 2 + 30, self.bottom_y + 5,
            fill='#4ECDC4', outline='white', width=1, tags='bottom_handle'
        )
        
        # 更新百分比显示
        self.top_label.config(text=f"起始：{self.get_top_percent():.1f}%")
        self.bottom_label.config(text=f"结束：{self.get_bottom_percent():.1f}%")
    
    def on_press(self, event):
        """鼠标按下事件"""
        # 检测点击位置
        if abs(event.y - self.top_y) < 15:
            self.dragging = 'top'
            self.drag_offset = event.y - self.top_y
        elif abs(event.y - self.bottom_y) < 15:
            self.dragging = 'bottom'
            self.drag_offset = event.y - self.bottom_y
    
    def on_drag(self, event):
        """鼠标拖拽事件"""
        if self.dragging == 'top':
            new_y = event.y - self.drag_offset
            # 限制范围：最小在顶部下方，最大在下边界上方(留最小间距)
            min_y = 0
            max_y = self.bottom_y - self.min_gap
            self.top_y = max(min_y, min(max_y, new_y))
            self.update_display()
        elif self.dragging == 'bottom':
            new_y = event.y - self.drag_offset
            # 限制范围：最大在底部，最小在上边界下方(留最小间距)
            max_y = self.display_height
            min_y = self.top_y + self.min_gap
            self.bottom_y = max(min_y, min(max_y, new_y))
            self.update_display()
    
    def on_release(self, event):
        """鼠标释放事件"""
        self.dragging = None
    
    def _format_time(self, seconds):
        """格式化时间显示"""
        mins = int(seconds // 60)
        secs = seconds % 60
        return f"⏱ {mins:02d}:{secs:05.2f}"
    
    def jump_time(self, delta):
        """跳转到指定时间"""
        new_time = self.current_time + delta
        # 限制在有效范围内
        new_time = max(0, min(new_time, self.video_duration))
        
        if abs(new_time - self.current_time) < 0.01:
            return  # 没有变化
        
        self.current_time = new_time
        
        # 提取新时间点的帧
        new_frame = extract_preview_frame(self.video_path, self.current_time)
        if new_frame:
            self.original_image = new_frame.copy()
            self.display_image = self.original_image.resize(
                (self.display_width, self.display_height), 
                Image.Resampling.LANCZOS
            )
            # 更新临时PNG
            self.display_image.save(self.temp_png.name, 'PNG')
            self.time_label.config(text=self._format_time(self.current_time))
            self.update_display()
    
    def on_confirm(self):
        """确认按钮点击"""
        self.parent.result = {
            'top_percent': self.get_top_percent() / 100,
            'bottom_percent': self.get_bottom_percent() / 100
        }
        self.parent.destroy()


def extract_preview_frame(video_path, timestamp=None):
    """从视频提取一帧用于预览
    
    Args:
        video_path: 视频文件路径
        timestamp: 时间戳（秒），如果为None则提取第一帧
    """
    with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp:
        tmp_path = tmp.name
    
    cmd = ['ffmpeg', '-hide_banner', '-loglevel', 'error']
    
    if timestamp is not None:
        cmd.extend(['-ss', str(timestamp)])
    
    cmd.extend([
        '-i', video_path,
        '-vframes', '1',
        '-q:v', '2',
        '-y',
        tmp_path
    ])
    
    try:
        subprocess.run(cmd, check=True, capture_output=True)
        img = Image.open(tmp_path)
        return img
    except Exception as e:
        print(f"⚠️ 无法提取预览帧: {e}")
        return None
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


def get_video_duration(video_path):
    """获取视频时长（秒）"""
    cmd = [
        'ffprobe',
        '-v', 'error',
        '-show_entries', 'format=duration',
        '-of', 'default=noprint_wrappers=1:nokey=1',
        video_path
    ]
    
    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        return float(result.stdout.strip())
    except Exception as e:
        print(f"⚠️ 无法获取视频时长: {e}")
        return 0


def get_video_dimensions(video_path):
    """获取视频分辨率"""
    cmd = [
        'ffprobe',
        '-v', 'error',
        '-select_streams', 'v:0',
        '-show_entries', 'stream=width,height',
        '-of', 'csv=p=0:s=x',
        video_path
    ]
    
    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        width, height = result.stdout.strip().split('x')
        return int(width), int(height)
    except Exception as e:
        print(f"⚠️ 无法获取视频尺寸: {e}")
        return None, None


def show_crop_selector(video_path):
    """显示裁剪区域选择器，返回用户选择的裁剪参数"""
    # 获取视频尺寸
    width, height = get_video_dimensions(video_path)
    if width is None:
        return None
    
    # 获取视频时长
    duration = get_video_duration(video_path)
    
    # 提取预览帧（从第0秒开始）
    frame = extract_preview_frame(video_path, 0)
    if frame is None:
        return None
    
    # 创建选择器窗口
    root = tk.Tk()
    root.title(f"裁剪区域选择 - {os.path.basename(video_path)}")
    root.configure(bg='#2b2b2b')
    root.minsize(900, 700)
    
    # 根据屏幕尺寸计算最佳窗口大小
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    win_width = min(int(screen_width * 0.85), 1600)
    win_height = min(int(screen_height * 0.85), 1000)
    x = (screen_width - win_width) // 2
    y = (screen_height - win_height) // 2
    root.geometry(f"{win_width}x{win_height}+{x}+{y}")
    
    # 初始化结果
    root.result = None
    
    # 创建选择器
    selector = CropSelector(root, frame, width, height, video_path, current_time=0, duration=duration)
    
    # 等待窗口关闭
    root.mainloop()
    
    return root.result


def video2image(path, crop_params=None):
    # 1. 检查输入路径
    if not os.path.exists(path):
        print(f"❌ 错误：视频文件不存在 → {path}")
        return False
    
    # 2. 硬编码输出目录为：视频所在目录下的 "视频名_frames" 文件夹
    abs_path = os.path.abspath(path)
    video_dir = os.path.dirname(abs_path)
    video_name = os.path.splitext(os.path.basename(abs_path))[0]
    
    # 2. 创建输出目录（自动处理路径空格）
    output_dir = os.path.join(video_dir, f"{video_name}_frames")
    os.makedirs(output_dir, exist_ok=True)
    output_pattern = os.path.join(output_dir, "frame_%04d.jpg")

    # 3. 构建FFmpeg命令
    if crop_params:
        top_percent = crop_params['top_percent']
        bottom_percent = crop_params['bottom_percent']
        height_ratio = bottom_percent - top_percent
        y_offset = top_percent
        crop_filter = f"crop=iw:ih*{height_ratio:.4f}:0:ih*{y_offset:.4f}"
    else:
        crop_filter = "crop=iw:ih*0.35:0:ih*0.65"
    
    cmd = [
        "ffmpeg",
        "-hide_banner",       # 隐藏版本信息
        "-loglevel", "error", # 只输出错误
        "-i", path,           # 输入视频
        "-vf", f"fps=1,{crop_filter}",
        "-q:v", "2",          # 高画质输出
        "-y",                 # 自动覆盖
        output_pattern        # 输出路径
    ]
    
    print(f"📐 裁剪参数: {crop_filter}")
    
    # 4. 执行命令
    try:
        subprocess.run(
            cmd, 
            check=True, 
            stdout=subprocess.DEVNULL, 
            stderr=subprocess.PIPE,
            text=True,
            timeout=600       # 10分钟超时保护
        )
        print(f"✅ 成功！抽帧完成 → 图片已保存至:\n   {output_dir}")
        return output_dir,video_name,video_dir
    
    except subprocess.TimeoutExpired:
        print("❌ 错误：处理超时（超过10分钟），已强制终止。请检查视频是否损坏。")
        return False

    except subprocess.CalledProcessError as e:
        print(f"❌ FFmpeg 执行失败！错误码: {e.returncode}")
        stderr_msg = e.stderr or ""
        if "Permission denied" in stderr_msg:
            print("💡 提示：权限拒绝！请检查 Linux 用户对输入视频和输出目录的读写权限 (chmod)。")
        else:
            print(f"错误详情:\n{stderr_msg.strip()}")
        return False


def main():
    # 配置命令行参数解析器
    parser = argparse.ArgumentParser(
        description="🎬 VideoShot: 从视频中每秒提取1帧高质量图像（自动保存在视频同级目录）。",
        formatter_class=argparse.RawTextHelpFormatter
    )
    
    # 只保留 -p 参数，设置为非必填
    parser.add_argument(
        "-p", "--path", 
        help="输入视频文件的路径 (如果不传此参数，将进入手动输入模式)"
    )
    
    # 解析参数
    args = parser.parse_args()
    
    # 判断是否通过命令行传入了路径
    video_path = args.path
    
    if not video_path:
        # 没传 -p 参数，进入手动交互模式
        video_path = input("🎬 请输入视频路径: ").strip('\'"')
        
    # 最终校验
    if not video_path:
        print("❌ 错误：未提供有效的视频路径，程序退出。")
        return

    print(f"\n🚀 正在处理: {video_path}\n")
    
    # 显示裁剪区域选择器
    print("📊 正在打开裁剪区域选择器...")
    crop_params = show_crop_selector(video_path)
    
    if crop_params:
        print(f"✅ 用户选择: 起始 {crop_params['top_percent']*100:.1f}%, 结束 {crop_params['bottom_percent']*100:.1f}%")
    else:
        print("⚠️ 未选择裁剪区域，使用默认值")
    
    # 执行核心逻辑
    output_dir,video_name,video_dir = video2image(video_path, crop_params)

    
    toocr(output_dir,video_dir,video_name)




if __name__ == "__main__":
    main()
