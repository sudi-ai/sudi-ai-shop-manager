import hashlib
import random
import tkinter as tk
from tkinter import ttk


APP_TITLE = "号码趣味测评"


def calc_result(last4: str) -> dict:
    """根据4位数字生成稳定的娱乐结果；同一号码每次结果一致。"""
    seed = int(hashlib.sha256(last4.encode("ascii")).hexdigest(), 16)
    rng = random.Random(seed)

    comments = [
        "稳稳向前型",
        "活力行动型",
        "温暖人缘型",
        "灵感创意型",
        "沉着成长型",
    ]
    colors = ["星空蓝", "阳光橙", "翡翠绿", "玫瑰红", "香槟金", "紫罗兰"]
    suggestions = ["长期使用", "不错，可以保留", "普通，建议换号"]

    return {
        "score": rng.randint(60, 98),
        "value": rng.randint(88, 6888),
        "wealth": rng.randint(55, 96),
        "people": rng.randint(55, 96),
        "career": rng.randint(55, 96),
        "numbers": rng.sample(range(1, 10), 3),
        "color": rng.choice(colors),
        "comment": rng.choice(comments),
        "suggestion": rng.choice(suggestions),
    }


class NumberFunApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(f"{APP_TITLE}｜抖音简洁版")
        self.root.geometry("440x680")
        self.root.resizable(False, False)
        self.root.configure(bg="#F5F7FB")

        self.pending_job = None
        self.current_number = ""
        self.result_for_copy = ""

        style = ttk.Style()
        style.configure("Big.TButton", font=("微软雅黑", 15, "bold"), padding=10)

        tk.Label(
            root,
            text="号码趣味测评",
            font=("微软雅黑", 27, "bold"),
            fg="#172B4D",
            bg="#F5F7FB",
        ).pack(pady=(24, 4))

        tk.Label(
            root,
            text="输入手机号后4位，看看你的趣味指数",
            font=("微软雅黑", 11),
            fg="#637083",
            bg="#F5F7FB",
        ).pack(pady=(0, 18))

        self.input_var = tk.StringVar()
        validate_cmd = root.register(self.only_ascii_digits)
        self.entry = ttk.Entry(
            root,
            textvariable=self.input_var,
            font=("Arial", 27, "bold"),
            width=9,
            justify="center",
            validate="key",
            validatecommand=(validate_cmd, "%P"),
        )
        self.entry.pack(ipady=7)
        self.entry.focus_set()

        self.status_var = tk.StringVar(value="请输入4位数字")
        tk.Label(
            root,
            textvariable=self.status_var,
            font=("微软雅黑", 11),
            fg="#E04B4B",
            bg="#F5F7FB",
        ).pack(pady=9)

        self.start_button = ttk.Button(
            root,
            text="开始测评",
            style="Big.TButton",
            command=self.start_calc,
        )
        self.start_button.pack(fill="x", padx=72, pady=(0, 14))

        self.result_card = tk.Frame(root, bg="#FFFFFF", highlightbackground="#DCE3EE", highlightthickness=1)
        self.result_card.pack(fill="x", padx=28, pady=4)

        self.score_var = tk.StringVar(value="综合趣味指数  --")
        tk.Label(
            self.result_card,
            textvariable=self.score_var,
            font=("微软雅黑", 20, "bold"),
            fg="#FF6B35",
            bg="#FFFFFF",
        ).pack(pady=(20, 12))

        self.detail_var = tk.StringVar(value="等待测评结果")
        tk.Label(
            self.result_card,
            textvariable=self.detail_var,
            font=("微软雅黑", 13),
            fg="#243B5A",
            bg="#FFFFFF",
            justify="left",
            anchor="w",
        ).pack(fill="x", padx=35, pady=(0, 20))

        button_row = ttk.Frame(root)
        button_row.pack(pady=18)
        self.copy_button = ttk.Button(button_row, text="复制结果", command=self.copy_result, state="disabled")
        self.copy_button.grid(row=0, column=0, padx=8)
        ttk.Button(button_row, text="重新输入", command=self.clear_all).grid(row=0, column=1, padx=8)

        self.topmost_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            root,
            text="直播时窗口保持最前",
            variable=self.topmost_var,
            command=self.toggle_topmost,
        ).pack()

        tk.Label(
            root,
            text="仅供娱乐 · 无科学依据 · 请勿据此消费或决策",
            font=("微软雅黑", 9),
            fg="#8993A4",
            bg="#F5F7FB",
        ).pack(side="bottom", pady=16)

        root.bind("<Return>", lambda _event: self.start_calc())

    @staticmethod
    def only_ascii_digits(value: str) -> bool:
        return len(value) <= 4 and all("0" <= char <= "9" for char in value)

    def start_calc(self):
        number = self.input_var.get()
        if len(number) != 4:
            self.status_var.set("请完整输入4位数字")
            return

        if self.pending_job is not None:
            self.root.after_cancel(self.pending_job)

        self.current_number = number
        self.start_button.configure(state="disabled")
        self.entry.configure(state="disabled")
        self.copy_button.configure(state="disabled")
        self.score_var.set("综合趣味指数  --")
        self.detail_var.set("正在生成趣味结果…")
        self.status_var.set("测评中 ·")
        self.animate(1)

    def animate(self, step: int):
        if step <= 3:
            self.status_var.set("测评中 " + "●" * step)
            self.pending_job = self.root.after(380, lambda: self.animate(step + 1))
            return

        self.pending_job = None
        self.show_result()

    def show_result(self):
        data = calc_result(self.current_number)
        lucky_numbers = "、".join(str(number) for number in data["numbers"])

        self.score_var.set(f"综合趣味指数  {data['score']}分")
        self.detail_var.set(
            f"号码尾号：{self.current_number}\n\n"
            f"号码娱乐价值：¥{data['value']}\n"
            f"财富活力：{data['wealth']}\n"
            f"人缘指数：{data['people']}\n"
            f"事业动力：{data['career']}\n\n"
            f"幸运数字：{lucky_numbers}\n"
            f"幸运颜色：{data['color']}\n"
            f"趣味标签：{data['comment']}\n"
            f"使用建议：{data['suggestion']}"
        )
        self.result_for_copy = (
            f"号码尾号 {self.current_number}｜综合趣味指数 {data['score']}分\n"
            f"号码娱乐价值 ¥{data['value']}｜建议：{data['suggestion']}\n"
            f"财富活力 {data['wealth']}｜人缘 {data['people']}｜事业动力 {data['career']}\n"
            f"幸运数字 {lucky_numbers}｜幸运颜色 {data['color']}｜{data['comment']}\n"
            "结果仅供娱乐，无科学依据。"
        )
        self.status_var.set("测评完成")
        self.copy_button.configure(state="normal")
        self.start_button.configure(state="normal")
        self.entry.configure(state="normal")

    def copy_result(self):
        if not self.result_for_copy:
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(self.result_for_copy)
        self.status_var.set("结果已复制")

    def clear_all(self):
        if self.pending_job is not None:
            self.root.after_cancel(self.pending_job)
            self.pending_job = None
        self.entry.configure(state="normal")
        self.start_button.configure(state="normal")
        self.input_var.set("")
        self.score_var.set("综合趣味指数  --")
        self.detail_var.set("等待测评结果")
        self.status_var.set("请输入4位数字")
        self.result_for_copy = ""
        self.copy_button.configure(state="disabled")
        self.entry.focus_set()

    def toggle_topmost(self):
        self.root.attributes("-topmost", bool(self.topmost_var.get()))


if __name__ == "__main__":
    window = tk.Tk()
    NumberFunApp(window)
    window.mainloop()
