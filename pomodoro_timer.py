#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
桌面番茄钟 - Pomodoro Timer
一个简洁易用的番茄工作法计时器
"""

import tkinter as tk
from tkinter import ttk
import threading
import time
import math
import os
import sys
from datetime import timedelta

# ============================================================
# 配置
# ============================================================
WORK_MINUTES = 25          # 专注时长（分钟）
SHORT_BREAK_MINUTES = 5    # 短休息时长（分钟）
LONG_BREAK_MINUTES = 15    # 长休息时长（分钟）
POMODOROS_BEFORE_LONG = 4  # 几个番茄后进入长休息

# 颜色主题 (暖番茄色系)
COLOR_BG = "#FFF5F0"           # 背景 - 暖白
COLOR_FRAME = "#FFFFFF"        # 卡片背景
COLOR_PRIMARY = "#E85D3F"      # 主色 - 番茄红
COLOR_PRIMARY_LIGHT = "#F08A70" # 主色浅
COLOR_TEXT = "#3D2C2A"         # 深色文字
COLOR_TEXT_LIGHT = "#8C7A76"   # 浅色文字
COLOR_WORK = "#E85D3F"         # 工作中 - 番茄红
COLOR_BREAK = "#4CAF73"        # 休息中 - 绿色
COLOR_PROGRESS_BG = "#FDE8E2"  # 进度条背景
COLOR_BUTTON_HOVER = "#D14A2E" # 按钮悬停
COLOR_BUTTON_TEXT = "#FFFFFF"  # 按钮文字
COLOR_SHADOW = "#F0E0DA"       # 阴影色

# 字体
FONT_FAMILY = "Microsoft YaHei UI"
FONT_TIMER = (FONT_FAMILY, 72, "bold")
FONT_LABEL = (FONT_FAMILY, 14)
FONT_BUTTON = (FONT_FAMILY, 12, "bold")
FONT_SMALL = (FONT_FAMILY, 10)
FONT_TITLE = (FONT_FAMILY, 18, "bold")
FONT_COUNT = (FONT_FAMILY, 11)


class PomodoroTimer:
    """番茄钟主应用"""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("🍅 番茄钟")
        self.root.geometry("420x580")
        self.root.resizable(True, True)
        self.root.minsize(360, 500)
        self.root.configure(bg=COLOR_BG)

        # 设置窗口图标（尝试多种方式）
        self._set_app_icon()

        # ---------- 状态变量 ----------
        self.work_seconds = WORK_MINUTES * 60
        self.short_break_seconds = SHORT_BREAK_MINUTES * 60
        self.long_break_seconds = LONG_BREAK_MINUTES * 60

        self.current_seconds = self.work_seconds        # 当前倒计时秒数
        self.total_seconds = self.work_seconds           # 当前阶段总秒数
        self.is_running = False
        self.is_paused = False
        self.current_phase = "work"       # "work" | "short_break" | "long_break"
        self.pomodoro_count = 0           # 已完成的番茄数
        self.always_on_top = tk.BooleanVar(value=True)

        # 线程控制
        self._timer_thread = None
        self._stop_event = threading.Event()

        # ---------- 构建 UI ----------
        self._build_ui()

        # ---------- 绑定事件 ----------
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        # 窗口置顶
        self.root.attributes("-topmost", True)

        # 居中显示
        self._center_window()

    # ============================================================
    # 图标
    # ============================================================
    def _set_app_icon(self):
        """生成一个简单的番茄图标"""
        try:
            # 用 tk 画一个番茄图标
            icon = tk.PhotoImage(width=64, height=64)
            # 先填充透明/白色背景
            for y in range(64):
                for x in range(64):
                    icon.put("#FFFFFF", (x, y))

            # 画番茄圆（简化版）
            cx, cy, r = 32, 36, 22
            for y in range(64):
                for x in range(64):
                    dx, dy = x - cx, y - cy
                    dist = math.sqrt(dx * dx + dy * dy)
                    # 番茄身体
                    if dist <= r and not (y < 10 and abs(x - cx) < 8):
                        icon.put("#E85D3F", (x, y))
                    # 高光
                    if dist <= r - 4 and x < cx + 4 and y < cy:
                        icon.put("#F08A70", (x, y))
                    # 叶子
                    if 6 <= y <= 18 and abs(x - cx) < 8 and dist > r:
                        icon.put("#4CAF73", (x, y))

            self.root.iconphoto(True, icon)
            self._icon = icon  # 保持引用防止被 GC
        except Exception:
            pass  # 图标加载失败不影响主功能

    # ============================================================
    # UI 构建
    # ============================================================
    def _build_ui(self):
        # 主容器
        main_frame = tk.Frame(self.root, bg=COLOR_BG)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

        # ---- 标题栏 ----
        title_bar = tk.Frame(main_frame, bg=COLOR_BG)
        title_bar.pack(fill=tk.X, pady=(0, 10))

        self.title_label = tk.Label(
            title_bar,
            text="🍅 番茄钟",
            font=FONT_TITLE,
            fg=COLOR_PRIMARY,
            bg=COLOR_BG,
        )
        self.title_label.pack(side=tk.LEFT)

        # 置顶开关
        pin_frame = tk.Frame(title_bar, bg=COLOR_BG)
        pin_frame.pack(side=tk.RIGHT)

        self.pin_check = tk.Checkbutton(
            pin_frame,
            text="📌 置顶",
            variable=self.always_on_top,
            command=self._toggle_always_on_top,
            font=FONT_SMALL,
            fg=COLOR_TEXT_LIGHT,
            bg=COLOR_BG,
            selectcolor=COLOR_BG,
            activebackground=COLOR_BG,
            activeforeground=COLOR_PRIMARY,
        )
        self.pin_check.pack(side=tk.RIGHT)

        # ---- 阶段标签 ----
        self.phase_label = tk.Label(
            main_frame,
            text="🍅 专注时间",
            font=(FONT_FAMILY, 15, "bold"),
            fg=COLOR_WORK,
            bg=COLOR_BG,
        )
        self.phase_label.pack(pady=(0, 5))

        # ---- 计时器卡片 ----
        card = tk.Frame(
            main_frame,
            bg=COLOR_FRAME,
            highlightbackground=COLOR_SHADOW,
            highlightthickness=1,
        )
        card.pack(fill=tk.X, pady=(0, 15))

        # 倒计时数字
        self.timer_label = tk.Label(
            card,
            text=self._format_time(self.current_seconds),
            font=FONT_TIMER,
            fg=COLOR_TEXT,
            bg=COLOR_FRAME,
        )
        self.timer_label.pack(pady=(30, 5))

        # 进度条
        self.progress = tk.Canvas(
            card,
            height=8,
            bg=COLOR_PROGRESS_BG,
            highlightthickness=0,
        )
        self.progress.pack(fill=tk.X, padx=30, pady=(0, 25))

        # 进度条绘制引用
        self._progress_bar_id = None
        self._draw_progress(1.0)

        # ---- 番茄计数 ----
        count_frame = tk.Frame(main_frame, bg=COLOR_BG)
        count_frame.pack(fill=tk.X, pady=(0, 15))

        count_label = tk.Label(
            count_frame,
            text="今日番茄：",
            font=FONT_SMALL,
            fg=COLOR_TEXT_LIGHT,
            bg=COLOR_BG,
        )
        count_label.pack(side=tk.LEFT)

        self.count_display = tk.Label(
            count_frame,
            text=self._get_tomato_icons(),
            font=(FONT_FAMILY, 14),
            fg=COLOR_PRIMARY,
            bg=COLOR_BG,
        )
        self.count_display.pack(side=tk.LEFT, padx=(5, 0))

        # ---- 按钮区 ----
        btn_frame = tk.Frame(main_frame, bg=COLOR_BG)
        btn_frame.pack(fill=tk.X, pady=(0, 10))

        # 主按钮（开始/暂停）
        self.start_btn = tk.Button(
            btn_frame,
            text="▶  开始专注",
            font=FONT_BUTTON,
            bg=COLOR_PRIMARY,
            fg=COLOR_BUTTON_TEXT,
            activebackground=COLOR_BUTTON_HOVER,
            activeforeground=COLOR_BUTTON_TEXT,
            relief=tk.FLAT,
            cursor="hand2",
            padx=20,
            pady=10,
            command=self._toggle_timer,
        )
        self.start_btn.pack(fill=tk.X, pady=(0, 8))

        # 辅助按钮行
        aux_frame = tk.Frame(btn_frame, bg=COLOR_BG)
        aux_frame.pack(fill=tk.X)

        self.reset_btn = tk.Button(
            aux_frame,
            text="↺ 重置",
            font=FONT_SMALL,
            bg=COLOR_FRAME,
            fg=COLOR_TEXT_LIGHT,
            activebackground=COLOR_SHADOW,
            activeforeground=COLOR_TEXT,
            relief=tk.FLAT,
            cursor="hand2",
            padx=12,
            pady=6,
            command=self._reset,
        )
        self.reset_btn.pack(side=tk.LEFT)

        self.skip_btn = tk.Button(
            aux_frame,
            text="⏭ 跳过",
            font=FONT_SMALL,
            bg=COLOR_FRAME,
            fg=COLOR_TEXT_LIGHT,
            activebackground=COLOR_SHADOW,
            activeforeground=COLOR_TEXT,
            relief=tk.FLAT,
            cursor="hand2",
            padx=12,
            pady=6,
            command=self._skip,
        )
        self.skip_btn.pack(side=tk.RIGHT)

        # ---- 预设时长快捷切换 ----
        preset_frame = tk.Frame(main_frame, bg=COLOR_BG)
        preset_frame.pack(fill=tk.X, pady=(5, 0))

        preset_label = tk.Label(
            preset_frame,
            text="时长预设：",
            font=FONT_SMALL,
            fg=COLOR_TEXT_LIGHT,
            bg=COLOR_BG,
        )
        preset_label.pack(side=tk.LEFT, padx=(0, 8))

        presets = [
            ("15分", 15),
            ("25分", 25),
            ("30分", 30),
            ("45分", 45),
        ]
        for text, minutes in presets:
            is_active = minutes == WORK_MINUTES
            btn = tk.Button(
                preset_frame,
                text=text,
                font=FONT_SMALL,
                bg=COLOR_PRIMARY if is_active else COLOR_FRAME,
                fg=COLOR_BUTTON_TEXT if is_active else COLOR_TEXT_LIGHT,
                activebackground=COLOR_PRIMARY_LIGHT,
                activeforeground=COLOR_BUTTON_TEXT,
                relief=tk.FLAT,
                cursor="hand2",
                padx=8,
                pady=4,
                command=lambda m=minutes: self._set_work_minutes(m),
            )
            btn.pack(side=tk.LEFT, padx=3)
            if not hasattr(self, "_preset_buttons"):
                self._preset_buttons = []
            self._preset_buttons.append(btn)

        # ---- 状态栏 ----
        self.status_label = tk.Label(
            main_frame,
            text="准备开始专注 🎯",
            font=FONT_SMALL,
            fg=COLOR_TEXT_LIGHT,
            bg=COLOR_BG,
        )
        self.status_label.pack(pady=(10, 0))

    # ============================================================
    # 进度条
    # ============================================================
    def _draw_progress(self, fraction):
        """绘制进度条，fraction 范围 0.0 ~ 1.0"""
        self.progress.delete("all")
        w = self.progress.winfo_width()
        h = self.progress.winfo_height()

        if w < 2:
            w = 360  # 默认宽度
        if h < 2:
            h = 8

        # 圆角背景
        self.progress.create_rectangle(
            0, 0, w, h,
            fill=COLOR_PROGRESS_BG,
            outline="",
            tags="bg",
        )

        # 进度前景
        fill_color = COLOR_BREAK if self.current_phase != "work" else COLOR_PRIMARY
        filled_w = max(0, int(w * fraction))
        if filled_w > 0:
            self.progress.create_rectangle(
                0, 0, filled_w, h,
                fill=fill_color,
                outline="",
                tags="fill",
            )

    # ============================================================
    # 时间格式化
    # ============================================================
    def _format_time(self, seconds):
        """将秒数格式化为 MM:SS"""
        m = seconds // 60
        s = seconds % 60
        return f"{m:02d}:{s:02d}"

    # ============================================================
    # 番茄计数图标
    # ============================================================
    def _get_tomato_icons(self):
        """返回番茄计数字符串"""
        if self.pomodoro_count == 0:
            return "—"
        return "🍅" * min(self.pomodoro_count, 12) + (
            f" ×{self.pomodoro_count}" if self.pomodoro_count > 6 else ""
        )

    # ============================================================
    # 计时器控制
    # ============================================================
    def _toggle_timer(self):
        """开始 / 暂停切换"""
        if not self.is_running:
            self._start()
        else:
            self._pause()

    def _start(self):
        """开始计时"""
        if self.is_running and not self.is_paused:
            return

        if self.is_paused:
            # 恢复
            self.is_paused = False
            self._stop_event.clear()
        else:
            # 新开始
            self.is_running = True
            self.is_paused = False
            self._stop_event.clear()

        self._update_button_state()
        self._timer_thread = threading.Thread(target=self._countdown, daemon=True)
        self._timer_thread.start()

    def _pause(self):
        """暂停计时"""
        self.is_paused = True
        self._stop_event.set()
        self._update_button_state()
        phase_name = self._get_phase_name()
        self.status_label.config(text=f"已暂停 — {phase_name}")

    def _reset(self):
        """重置当前阶段"""
        self._stop_event.set()
        self.is_running = False
        self.is_paused = False
        self._reset_current_phase_seconds()
        self._update_display()
        self._update_button_state()
        self.status_label.config(text="已重置 — 准备开始 🎯")

    def _skip(self):
        """跳过当前阶段"""
        self._stop_event.set()
        self.is_running = False
        self.is_paused = False
        self._on_phase_complete()

    def _reset_current_phase_seconds(self):
        """重置当前阶段的秒数"""
        if self.current_phase == "work":
            self.current_seconds = self.work_seconds
            self.total_seconds = self.work_seconds
        elif self.current_phase == "short_break":
            self.current_seconds = self.short_break_seconds
            self.total_seconds = self.short_break_seconds
        else:
            self.current_seconds = self.long_break_seconds
            self.total_seconds = self.long_break_seconds

    # ============================================================
    # 倒计时线程
    # ============================================================
    def _countdown(self):
        """倒计时主循环（在后台线程中运行）"""
        while self.current_seconds > 0 and not self._stop_event.is_set():
            time.sleep(1)
            if self._stop_event.is_set():
                return
            self.current_seconds -= 1
            # 在主线程更新 UI
            self.root.after(0, self._update_display)

        if not self._stop_event.is_set():
            # 计时结束
            self.root.after(0, self._on_phase_complete)

    def _update_display(self):
        """更新计时器显示"""
        self.timer_label.config(text=self._format_time(self.current_seconds))
        fraction = self.current_seconds / self.total_seconds if self.total_seconds > 0 else 0
        self._draw_progress(fraction)

        # 更新状态文字
        if self.is_running and not self.is_paused:
            phase_name = self._get_phase_name()
            self.status_label.config(text=f"{phase_name} · {self._format_time(self.current_seconds)}")

    def _update_button_state(self):
        """更新按钮文字和颜色"""
        if self.is_running and not self.is_paused:
            self.start_btn.config(text="⏸  暂停")
        elif self.is_paused:
            self.start_btn.config(text="▶  继续")
        else:
            if self.current_phase == "work":
                self.start_btn.config(text="▶  开始专注")
            else:
                self.start_btn.config(text="▶  开始休息")

    # ============================================================
    # 阶段完成
    # ============================================================
    def _on_phase_complete(self):
        """当前阶段完成，切换到下一阶段"""
        self.is_running = False
        self.is_paused = False
        self._stop_event.set()

        if self.current_phase == "work":
            # 完成一个番茄
            self.pomodoro_count += 1
            self.count_display.config(text=self._get_tomato_icons())

            # 判断下一个休息类型
            if self.pomodoro_count % POMODOROS_BEFORE_LONG == 0:
                self.current_phase = "long_break"
                self.current_seconds = self.long_break_seconds
                self.total_seconds = self.long_break_seconds
            else:
                self.current_phase = "short_break"
                self.current_seconds = self.short_break_seconds
                self.total_seconds = self.short_break_seconds
        else:
            # 休息结束，回到工作
            self.current_phase = "work"
            self.current_seconds = self.work_seconds
            self.total_seconds = self.work_seconds

        self._update_display()
        self._update_button_state()
        self._update_phase_label()

        # 通知
        self._notify()
        self._flash_window()

    # ============================================================
    # 通知与提醒
    # ============================================================
    def _notify(self):
        """播放声音并显示完成信息"""
        # Windows 系统提示音
        try:
            if sys.platform == "win32":
                import winsound
                if self.current_phase == "work":
                    # 休息结束，该工作了
                    winsound.MessageBeep(winsound.MB_ICONINFORMATION)
                    self.root.after(200, lambda: winsound.MessageBeep(winsound.MB_ICONINFORMATION))
                else:
                    # 工作完成！
                    winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
                    self.root.after(200, lambda: winsound.Beep(800, 300))
                    self.root.after(500, lambda: winsound.Beep(1000, 300))
                    self.root.after(800, lambda: winsound.Beep(1200, 400))
            else:
                # 跨平台方案
                self.root.bell()
        except Exception:
            self.root.bell()

        # 更新状态
        if self.current_phase == "work":
            msg = "休息结束！开始新的番茄 🍅"
        elif self.current_phase == "short_break":
            msg = f"番茄完成！🎉 休息 {SHORT_BREAK_MINUTES} 分钟吧~"
        else:
            msg = f"已完成 {self.pomodoro_count} 个番茄！🌟 来个长休息吧~"

        self.status_label.config(text=msg)

    def _flash_window(self):
        """窗口闪烁提醒"""
        try:
            self.root.attributes("-topmost", True)
            self.root.focus_force()
            original_bg = self.root.cget("bg")
            for i in range(3):
                self.root.after(i * 300, lambda: self.root.configure(bg="#FFE0D5"))
                self.root.after(i * 300 + 150, lambda: self.root.configure(bg=original_bg))
        except Exception:
            pass

    # ============================================================
    # UI 辅助
    # ============================================================
    def _get_phase_name(self):
        """获取当前阶段名称"""
        if self.current_phase == "work":
            return "🍅 专注时间"
        elif self.current_phase == "short_break":
            return "☕ 短休息"
        else:
            return "🌟 长休息"

    def _update_phase_label(self):
        """更新阶段标签"""
        name = self._get_phase_name()
        self.phase_label.config(text=name)
        if self.current_phase == "work":
            self.phase_label.config(fg=COLOR_WORK)
        else:
            self.phase_label.config(fg=COLOR_BREAK)

        # 更新进度条颜色
        self._draw_progress(
            self.current_seconds / self.total_seconds if self.total_seconds > 0 else 0
        )

    def _toggle_always_on_top(self):
        """切换窗口置顶"""
        self.root.attributes("-topmost", self.always_on_top.get())

    def _set_work_minutes(self, minutes):
        """设置工作时长"""
        global WORK_MINUTES
        WORK_MINUTES = minutes
        self.work_seconds = minutes * 60

        # 如果当前在工作阶段，重置
        if self.current_phase == "work":
            self._stop_event.set()
            self.is_running = False
            self.is_paused = False
            self._reset_current_phase_seconds()
            self._update_display()
            self._update_button_state()

        # 更新预设按钮样式
        for btn in self._preset_buttons:
            btn_text = btn.cget("text")
            btn_minutes = int(btn_text.replace("分", ""))
            if btn_minutes == minutes:
                btn.config(bg=COLOR_PRIMARY, fg=COLOR_BUTTON_TEXT)
            else:
                btn.config(bg=COLOR_FRAME, fg=COLOR_TEXT_LIGHT)

        self.status_label.config(text=f"工作时长已设为 {minutes} 分钟 ✅")

    def _center_window(self):
        """窗口居中"""
        self.root.update_idletasks()
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.root.geometry(f"+{x}+{y}")

    def _on_close(self):
        """关闭窗口"""
        self._stop_event.set()
        self.root.destroy()

    # ============================================================
    # 运行
    # ============================================================
    def run(self):
        """启动应用"""
        # 绑定窗口大小变化事件以重绘进度条
        self.root.bind("<Configure>", self._on_resize)
        self.root.mainloop()

    def _on_resize(self, event):
        """窗口大小变化时重绘进度条"""
        if event.widget == self.root:
            fraction = self.current_seconds / self.total_seconds if self.total_seconds > 0 else 0
            self._draw_progress(fraction)


# ============================================================
# 入口
# ============================================================
if __name__ == "__main__":
    app = PomodoroTimer()
    app.run()
