import winreg
import json
import tkinter as tk
from tkinter import ttk, messagebox
import threading
import os
import sys
from datetime import datetime


REG_PATH = r"Software\Hypergryph\Arknights"

# 获取程序所在目录（支持打包后的exe）
if getattr(sys, 'frozen', False):
    # 如果是打包后的exe
    APP_DIR = os.path.dirname(sys.executable)
else:
    # 如果是Python脚本
    APP_DIR = os.path.dirname(os.path.abspath(__file__))

BACKUP_DIR = os.path.join(APP_DIR, "backup")

# 按键名称中文映射
KEY_NAMES_CN = {
    "CHANGE_SPEED": "战斗内变速",
    "RELEASE_SKILL": "释放技能",
    "RETREAT_CHAR": "撤退干员",
    "ESC": "暂停",
    "HOME_KEY": "导航栏",
    "MOVE_FORWARD": "向前移动",
    "MOVE_BACKWARD": "向后移动",
    "MOVE_TO_LEFT": "向左移动",
    "MOVE_TO_RIGHT": "向右移动",
}

# 键位显示映射
def format_key_display(key_id):
    """将keyId格式化为友好显示"""
    if key_id.startswith("alpha"):
        return key_id[5:].upper()
    elif key_id.startswith("key"):
        return key_id[3:]
    elif key_id.startswith("num"):
        return key_id[3:]
    return key_id


# 键盘按键映射到keyId格式
def tk_key_to_keyid(tk_key):
    """将tkinter按键事件转换为游戏keyId格式"""
    # 字母键
    if len(tk_key) == 1 and tk_key.isalpha():
        return f"alpha{tk_key.upper()}"
    # 数字键
    elif len(tk_key) == 1 and tk_key.isdigit():
        return f"num{tk_key}"
    # 特殊键
    special_keys = {
        "space": "keySpace",
        "Escape": "keyEscape",
        "Return": "keyReturn",
        "Tab": "keyTab",
        "BackSpace": "keyBackspace",
        "Delete": "keyDelete",
        "Insert": "keyInsert",
        "Home": "keyHome",
        "End": "keyEnd",
        "Prior": "keyPageUp",
        "Next": "keyPageDown",
        "Left": "keyLeftArrow",
        "Right": "keyRightArrow",
        "Up": "keyUpArrow",
        "Down": "keyDownArrow",
        "Shift_L": "keyLeftShift",
        "Shift_R": "keyRightShift",
        "Control_L": "keyLeftCtrl",
        "Control_R": "keyRightCtrl",
        "Alt_L": "keyLeftAlt",
        "Alt_R": "keyRightAlt",
    }
    if tk_key in special_keys:
        return special_keys[tk_key]
    
    # F键
    if tk_key.startswith("F") and len(tk_key) <= 3:
        try:
            f_num = int(tk_key[1:])
            if 1 <= f_num <= 12:
                return f"key{tk_key}"
        except ValueError:
            pass
    
    return None


class ArknightsKeybindEditor:
    def __init__(self, root):
        self.root = root
        self.root.title("明日方舟键位设置编辑器")
        self.root.geometry("650x750")
        
        self.reg_value_name = None
        self.keybindings = {}
        self.current_editing = None
        self.buttons = {}
        
        # 创建备份目录
        if not os.path.exists(BACKUP_DIR):
            os.makedirs(BACKUP_DIR)
        
        self.setup_ui()
        self.load_from_registry()
        
        # 首次启动自动备份
        self.auto_backup_on_first_run()
    
    def setup_ui(self):
        # 标题
        title_label = tk.Label(
            self.root, 
            text="明日方舟键位设置", 
            font=("Microsoft YaHei UI", 16, "bold")
        )
        title_label.pack(pady=10)
        
        # 日志文本框
        log_frame = ttk.Frame(self.root)
        log_frame.pack(fill=tk.X, padx=20, pady=5)
        
        tk.Label(
            log_frame,
            text="状态日志：",
            font=("Microsoft YaHei UI", 9),
            fg="gray"
        ).pack(anchor="w")
        
        log_text_frame = ttk.Frame(log_frame)
        log_text_frame.pack(fill=tk.X)
        
        self.log_text = tk.Text(
            log_text_frame,
            height=4,
            font=("Consolas", 9),
            bg="#F5F5F5",
            relief=tk.SUNKEN,
            wrap=tk.WORD
        )
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        log_scrollbar = ttk.Scrollbar(log_text_frame, command=self.log_text.yview)
        log_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.config(yscrollcommand=log_scrollbar.set)
        
        # 说明
        info_label = tk.Label(
            self.root,
            text="点击右侧按钮，然后按下你想要设置的键位",
            font=("Microsoft YaHei UI", 10),
            fg="gray"
        )
        info_label.pack(pady=5)
        
        # 状态提示标签
        self.status_label = tk.Label(
            self.root,
            text="就绪",
            font=("Microsoft YaHei UI", 11, "bold"),
            fg="blue",
            bg="#E3F2FD",
            relief=tk.RIDGE,
            padx=10,
            pady=5
        )
        self.status_label.pack(pady=5, fill=tk.X, padx=20)
        
        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建键位设置列表
        for i, (key, name) in enumerate(KEY_NAMES_CN.items()):
            row_frame = ttk.Frame(main_frame)
            row_frame.pack(fill=tk.X, pady=5)
            
            # 功能名称
            name_label = tk.Label(
                row_frame,
                text=name,
                font=("Microsoft YaHei UI", 11),
                width=15,
                anchor="w"
            )
            name_label.pack(side=tk.LEFT, padx=5)
            
            # 当前键位显示
            key_display = tk.Label(
                row_frame,
                text="...",
                font=("Microsoft YaHei UI", 11),
                width=10,
                relief=tk.SUNKEN,
                bg="white"
            )
            key_display.pack(side=tk.LEFT, padx=5)
            
            # 修改按钮
            edit_btn = tk.Button(
                row_frame,
                text="修改",
                font=("Microsoft YaHei UI", 10),
                command=lambda k=key: self.start_edit(k)
            )
            edit_btn.pack(side=tk.LEFT, padx=5)
            
            # 取消按钮
            cancel_btn = tk.Button(
                row_frame,
                text="✖",
                font=("Microsoft YaHei UI", 9),
                fg="red",
                command=lambda k=key: self.cancel_edit_specific(k),
                width=2
            )
            cancel_btn.pack(side=tk.LEFT, padx=2)
            cancel_btn.pack_forget()  # 默认隐藏
            
            self.buttons[key] = {
                "display": key_display,
                "button": edit_btn,
                "cancel": cancel_btn
            }
        
        # 底部按钮
        bottom_frame = ttk.Frame(self.root, padding="10")
        bottom_frame.pack(side=tk.BOTTOM, fill=tk.X)
        
        # 第一行按钮
        button_row1 = ttk.Frame(bottom_frame)
        button_row1.pack(fill=tk.X, pady=(0, 5))
        
        save_btn = tk.Button(
            button_row1,
            text="保存到注册表",
            font=("Microsoft YaHei UI", 11, "bold"),
            bg="#4CAF50",
            fg="white",
            command=self.save_to_registry,
            height=2
        )
        save_btn.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        reload_btn = tk.Button(
            button_row1,
            text="重新加载",
            font=("Microsoft YaHei UI", 11),
            command=self.load_from_registry,
            height=2
        )
        reload_btn.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        # 第二行按钮（备份和还原）
        button_row2 = ttk.Frame(bottom_frame)
        button_row2.pack(fill=tk.X)
        
        backup_btn = tk.Button(
            button_row2,
            text="备份注册表",
            font=("Microsoft YaHei UI", 10),
            bg="#2196F3",
            fg="white",
            command=self.backup_registry,
            height=2
        )
        backup_btn.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        restore_btn = tk.Button(
            button_row2,
            text="还原注册表",
            font=("Microsoft YaHei UI", 10),
            bg="#FF9800",
            fg="white",
            command=self.restore_registry,
            height=2
        )
        restore_btn.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        # 绑定全局按键事件
        self.root.bind("<Key>", self.on_key_press)
    
    def log(self, message, level="info"):
        """在日志框中显示消息"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        prefix = "[信息]" if level == "info" else "[错误]" if level == "error" else "[成功]"
        log_line = f"{timestamp} {prefix} {message}\n"
        
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, log_line)
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)
    
    def load_from_registry(self):
        """从注册表加载当前键位设置"""
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_PATH, 0, winreg.KEY_READ) as key:
                index = 0
                while True:
                    try:
                        value_name, value_data, value_type = winreg.EnumValue(key, index)
                    except OSError:
                        break
                    index += 1
                    
                    if not value_name.startswith("KEYBOARD_SETTING_"):
                        continue
                    if value_type != winreg.REG_BINARY:
                        continue
                    
                    # 解析数据
                    if value_data and value_data[-1] == 0:
                        value_data = value_data[:-1]
                    text = value_data.decode("utf-8", errors="ignore")
                    
                    try:
                        data = json.loads(text)
                        self.reg_value_name = value_name
                        self.keybindings = data
                        self.update_display()
                        self.log(f"已加载键位设置: {value_name}", "success")
                        return
                    except json.JSONDecodeError:
                        continue
                
                self.log("未找到有效的键位设置", "error")
        except Exception as e:
            self.log(f"读取注册表失败: {e}", "error")
    
    def update_display(self):
        """更新界面显示的键位"""
        for key, widgets in self.buttons.items():
            if key in self.keybindings and "keyId" in self.keybindings[key]:
                key_id = self.keybindings[key]["keyId"]
                display_text = format_key_display(key_id)
                widgets["display"].config(text=display_text)
            else:
                widgets["display"].config(text="未设置")
    
    def start_edit(self, key_name):
        """开始编辑某个键位"""
        # 先取消之前的编辑
        if self.current_editing:
            self.cancel_edit_specific(self.current_editing)
        
        self.current_editing = key_name
        self.buttons[key_name]["button"].config(
            text="按下新键位...",
            bg="#FFC107"
        )
        self.buttons[key_name]["display"].config(bg="#FFECB3")
        self.buttons[key_name]["cancel"].pack(side=tk.LEFT, padx=2)
        
        # 更新状态提示
        cn_name = KEY_NAMES_CN.get(key_name, key_name)
        self.status_label.config(
            text=f"正在设置【{cn_name}】- 请按下新的键位",
            fg="red",
            bg="#FFEBEE"
        )
        
        # 强制窗口获取焦点
        self.root.focus_force()
    
    def on_key_press(self, event):
        """处理按键事件"""
        if self.current_editing is None:
            return
        
        # 转换按键为keyId格式
        new_key_id = tk_key_to_keyid(event.keysym)
        
        if new_key_id is None:
            self.status_label.config(
                text=f"不支持的按键: {event.keysym}，请按其他键",
                fg="orange",
                bg="#FFF3E0"
            )
            return
        
        # 更新键位
        if self.current_editing in self.keybindings:
            self.keybindings[self.current_editing]["keyId"] = new_key_id
        else:
            self.keybindings[self.current_editing] = {
                "keyId": new_key_id,
                "virtualButtonEnum": 0
            }
        
        # 更新显示
        display_text = format_key_display(new_key_id)
        self.buttons[self.current_editing]["display"].config(
            text=display_text,
            bg="#C8E6C9"
        )
        self.buttons[self.current_editing]["button"].config(
            text="修改",
            bg="SystemButtonFace"
        )
        self.buttons[self.current_editing]["cancel"].pack_forget()
        
        # 更新状态
        cn_name = KEY_NAMES_CN.get(self.current_editing, self.current_editing)
        self.status_label.config(
            text=f"【{cn_name}】已设置为: {display_text}",
            fg="green",
            bg="#E8F5E9"
        )
        
        self.current_editing = None
        
        # 延迟恢复显示颜色
        self.root.after(1000, lambda: self.reset_display_color())
    
    def cancel_edit_specific(self, key_name):
        """取消特定键位的编辑"""
        if self.current_editing == key_name:
            self.buttons[key_name]["button"].config(
                text="修改",
                bg="SystemButtonFace"
            )
            self.buttons[key_name]["display"].config(bg="white")
            self.buttons[key_name]["cancel"].pack_forget()
            self.status_label.config(
                text="就绪",
                fg="blue",
                bg="#E3F2FD"
            )
            self.current_editing = None
    
    def reset_display_color(self):
        """重置所有显示框的颜色"""
        for key, widgets in self.buttons.items():
            if widgets["display"]["bg"] == "#C8E6C9":
                widgets["display"].config(bg="white")
    
    def save_to_registry(self):
        """保存到注册表"""
        if not self.reg_value_name:
            self.log("未加载任何键位设置", "error")
            return
        
        try:
            # 转换为JSON
            json_text = json.dumps(self.keybindings, ensure_ascii=False, separators=(",", ":"))
            data = json_text.encode("utf-8") + b"\x00"
            
            # 写入注册表
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER, 
                REG_PATH, 
                0, 
                winreg.KEY_SET_VALUE
            ) as key:
                winreg.SetValueEx(key, self.reg_value_name, 0, winreg.REG_BINARY, data)
            
            self.log("键位设置已保存到注册表！", "success")
        except Exception as e:
            self.log(f"保存失败: {e}", "error")
    
    def auto_backup_on_first_run(self):
        """首次启动时自动备份"""
        backup_files = [f for f in os.listdir(BACKUP_DIR) if f.startswith("keybind_backup_")]
        if not backup_files:
            # 如果没有备份文件，自动创建一个
            if self.reg_value_name and self.keybindings:
                self.backup_registry(auto=True)
    
    def backup_registry(self, auto=False):
        """备份当前注册表设置"""
        if not self.reg_value_name:
            self.log("未加载任何键位设置", "error")
            return
        
        try:
            # 生成备份文件名
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_file = os.path.join(BACKUP_DIR, f"keybind_backup_{timestamp}.json")
            
            # 保存到文件
            backup_data = {
                "value_name": self.reg_value_name,
                "keybindings": self.keybindings,
                "backup_time": timestamp
            }
            
            with open(backup_file, "w", encoding="utf-8") as f:
                json.dump(backup_data, f, ensure_ascii=False, indent=2)
            
            if auto:
                self.log(f"已自动备份到: {os.path.basename(backup_file)}", "success")
            else:
                self.log(f"已备份到: {os.path.basename(backup_file)}", "success")
        except Exception as e:
            self.log(f"备份失败: {e}", "error")
    
    def restore_registry(self):
        """从最新的备份文件还原注册表"""
        try:
            backup_files = sorted(
                [f for f in os.listdir(BACKUP_DIR) if f.startswith("keybind_backup_") and f.endswith(".json")],
                reverse=True
            )
            
            if not backup_files:
                self.log("没有找到备份文件", "error")
                return
            
            # 使用最新的备份
            latest_backup = backup_files[0]
            backup_path = os.path.join(BACKUP_DIR, latest_backup)
            
            # 读取备份文件
            with open(backup_path, "r", encoding="utf-8") as f:
                backup_data = json.load(f)
            
            value_name = backup_data["value_name"]
            keybindings = backup_data["keybindings"]
            
            # 写入注册表
            json_text = json.dumps(keybindings, ensure_ascii=False, separators=(",", ":"))
            data = json_text.encode("utf-8") + b"\x00"
            
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                REG_PATH,
                0,
                winreg.KEY_SET_VALUE
            ) as key:
                winreg.SetValueEx(key, value_name, 0, winreg.REG_BINARY, data)
            
            self.log(f"已从备份还原: {latest_backup}", "success")
            # 自动重新加载
            self.load_from_registry()
            
        except Exception as e:
            self.log(f"还原失败: {e}", "error")


def main():
    root = tk.Tk()
    app = ArknightsKeybindEditor(root)
    root.mainloop()


if __name__ == "__main__":
    main()
