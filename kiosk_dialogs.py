from collections import Counter
import os
import tkinter as tk
from tkinter import messagebox, ttk

try:
    from PIL import Image, ImageTk

    HAS_PIL = True
except ImportError:
    HAS_PIL = False

from option_manager import OptionManager
from product_manager import VALID_TEMP_TYPES


# 창 가운데 배치
def center_window(win, width, height, top_align=False):
    win.update_idletasks()
    screen_w = win.winfo_screenwidth()
    screen_h = win.winfo_screenheight()
    target_h = min(height, max(540, screen_h - 30)) if top_align else height
    pos_x = max(0, (screen_w - width) // 2)
    pos_y = 0 if top_align else max(0, (screen_h - target_h) // 2)
    win.geometry(f"{width}x{target_h}+{pos_x}+{pos_y}")


# 온도 종류 확인
def get_temp_type(product):
    raw = (getattr(product, "temp_type", "BOTH") or "BOTH").strip().upper()
    return raw if raw in VALID_TEMP_TYPES else "BOTH"


class KioskImageStore:
    def __init__(self, images_dir="data/images"):
        self.images_dir = images_dir
        self.images = []

    # 이미지 삭제
    def clear(self):
        self.images.clear()

    # 이미지 불러오기
    def load(self, product_name, width=210, height=185):
        image_path = os.path.join(self.images_dir, f"{product_name}.png")
        if not os.path.isfile(image_path):
            return None

        try:
            if HAS_PIL:
                pil_img = Image.open(image_path)
                orig_w, orig_h = pil_img.size
                if orig_w <= 0 or orig_h <= 0:
                    return None

                scale = min(width / orig_w, height / orig_h)
                target_w = max(1, int(round(orig_w * scale)))
                target_h = max(1, int(round(orig_h * scale)))

                resample = (
                    Image.Resampling.LANCZOS
                    if hasattr(Image, "Resampling")
                    else Image.LANCZOS
                )
                resized = pil_img.resize((target_w, target_h), resample)
                tk_img = ImageTk.PhotoImage(resized)
            else:
                tk_img = tk.PhotoImage(file=image_path)
                orig_w, orig_h = tk_img.width(), tk_img.height()
                if orig_w > 0 and orig_h > 0:
                    factor = max(
                        1,
                        int((orig_w + width - 1) // width),
                        int((orig_h + height - 1) // height),
                    )
                    if factor > 1:
                        tk_img = tk_img.subsample(factor, factor)

            self.images.append(tk_img)
            return tk_img
        except Exception:
            return None


# 상품 옵션 선택 팝업
def ask_options_dialog(parent, product, image_store):
    temp_type = get_temp_type(product)
    has_temp = temp_type in ("BOTH", "HOT", "ICE")
    hide_temp = temp_type != "BOTH"
    force_temp = temp_type if temp_type in ("HOT", "ICE") else None

    raw_options = getattr(product, "options", None)
    options_dict = raw_options if isinstance(raw_options, dict) else {}

    dialog = tk.Toplevel(parent)
    dialog.title("상품 주문")
    center_window(dialog, 460, 780 if hide_temp else 820, top_align=True)
    dialog.configure(bg="#ffffff")
    dialog.transient(parent)
    dialog.grab_set()

    qty_var = tk.IntVar(value=1)
    temp_var = tk.StringVar(value=force_temp if force_temp is not None else "ICE")
    opt_counts = {
        opt_name: 0 for opt_name in options_dict if opt_name not in ("ICE", "HOT")
    }
    opt_count_labels = {}
    dialog_images = []

    tk.Label(
        dialog,
        text=product.name,
        font=("맑은 고딕", 18, "bold"),
        bg="#ffffff",
        fg="#111827",
    ).pack(pady=(14, 2))

    tk.Label(
        dialog,
        text=f"{product.price:,}원",
        font=("맑은 고딕", 11),
        bg="#ffffff",
        fg="#6b7280",
    ).pack(pady=(0, 8))

    img_banner = tk.Frame(dialog, bg="#ffffff", height=210)
    img_banner.pack(fill=tk.X, padx=24)
    img_banner.pack_propagate(False)

    tk_img = image_store.load(product.name, width=360, height=200)
    if tk_img is not None:
        dialog_images.append(tk_img)
        lbl = tk.Label(img_banner, image=tk_img, bg="#ffffff")
        lbl.image = tk_img
        lbl.place(relx=0.5, rely=0.5, anchor="center")
    else:
        tk.Label(
            img_banner,
            text="음식 이미지",
            font=("맑은 고딕", 11),
            bg="#e5e7eb",
            fg="#6b7280",
        ).place(relx=0.5, rely=0.5, anchor="center", relwidth=1, relheight=1)

    btn_bar = tk.Frame(dialog, bg="#ffffff")
    btn_bar.pack(side=tk.BOTTOM, fill=tk.X, padx=24, pady=(0, 14))

    total_label = tk.Label(
        dialog,
        text=f"총 금액: {product.price:,}원",
        font=("맑은 고딕", 14, "bold"),
        bg="#ffffff",
        fg="#111827",
        anchor="e",
    )
    total_label.pack(side=tk.BOTTOM, fill=tk.X, padx=24, pady=(4, 8))

    # 선택한 옵션
    def build_selected_options():
        selected = []
        if force_temp is not None:
            selected.append(force_temp)
        elif has_temp:
            selected.append(temp_var.get())
        for name, cnt in opt_counts.items():
            if cnt > 0:
                selected.extend([name] * cnt)
        return selected

    option_manager = OptionManager()

    # 옵션 요약, 총 금액 계산
    def refresh_summary_and_total():
        selected = build_selected_options()
        summary_label.config(
            text="선택 옵션: "
            + option_manager.format_options_summary(selected, compact_extra=True)
        )
        unit_price = product.price + sum(options_dict.get(opt, 0) for opt in selected)
        total_label.config(text=f"총 금액: {unit_price * qty_var.get():,}원")

    temp_buttons = {}

    # hot/ice버튼 누르는 경우
    def select_temp(choice):
        temp_var.set(choice)
        for mode, btn in temp_buttons.items():
            active_bg = "#2563eb" if mode == "ICE" else "#dc2626"
            btn.config(
                bg=active_bg if mode == choice else "#e5e7eb",
                fg="#ffffff" if mode == choice else "#111827",
            )
        refresh_summary_and_total()

    if not hide_temp:
        temp_box = tk.Frame(
            dialog,
            bg="#ffffff",
            highlightbackground="#374151",
            highlightthickness=1,
            padx=16,
            pady=8,
        )
        temp_box.pack(fill=tk.X, padx=24, pady=(10, 8))
        tk.Label(
            temp_box,
            text="온도 선택",
            font=("맑은 고딕", 12, "bold"),
            bg="#ffffff",
            fg="#111827",
        ).pack(side=tk.LEFT)
        temp_btn_grp = tk.Frame(temp_box, bg="#ffffff")
        temp_btn_grp.pack(side=tk.RIGHT)
        for mode in ("HOT", "ICE"):
            btn = tk.Button(
                temp_btn_grp,
                text=mode,
                font=("맑은 고딕", 11, "bold"),
                relief=tk.FLAT,
                width=7,
                cursor="hand2",
                command=lambda m=mode: select_temp(m),
            )
            btn.pack(side=tk.LEFT, padx=(6, 0))
            temp_buttons[mode] = btn

    qty_box = tk.Frame(
        dialog,
        bg="#ffffff",
        highlightbackground="#374151",
        highlightthickness=1,
        padx=16,
        pady=8,
    )
    qty_box.pack(fill=tk.X, padx=24, pady=(10 if hide_temp else 0, 8))
    tk.Label(
        qty_box,
        text="수량",
        font=("맑은 고딕", 12, "bold"),
        bg="#ffffff",
        fg="#111827",
    ).pack(side=tk.LEFT)

    qty_ctrl = tk.Frame(qty_box, bg="#ffffff")
    qty_ctrl.pack(side=tk.RIGHT)
    qty_value_label = tk.Label(
        qty_ctrl,
        text="1",
        font=("맑은 고딕", 13, "bold"),
        bg="#ffffff",
        fg="#111827",
        width=4,
    )

    # 수량 변경
    def update_qty(delta):
        new_q = qty_var.get() + delta
        if new_q < 1:
            return
        if new_q > 10:
            messagebox.showwarning(
                "수량 제한",
                "한 상품은 최대 10개까지만 선택 가능합니다.",
                parent=dialog,
            )
            return
        qty_var.set(new_q)
        qty_value_label.config(text=str(new_q))
        refresh_summary_and_total()

    tk.Button(
        qty_ctrl,
        text="-",
        font=("맑은 고딕", 12, "bold"),
        bg="#e5e7eb",
        fg="#111827",
        relief=tk.FLAT,
        width=3,
        command=lambda: update_qty(-1),
    ).pack(side=tk.LEFT)
    qty_value_label.pack(side=tk.LEFT)
    tk.Button(
        qty_ctrl,
        text="+",
        font=("맑은 고딕", 12, "bold"),
        bg="#e5e7eb",
        fg="#111827",
        relief=tk.FLAT,
        width=3,
        command=lambda: update_qty(1),
    ).pack(side=tk.LEFT)

    opt_box = tk.Frame(
        dialog,
        bg="#ffffff",
        highlightbackground="#374151",
        highlightthickness=1,
        padx=14,
        pady=10,
    )
    opt_box.pack(fill=tk.X, padx=24, pady=(0, 6))
    tk.Label(
        opt_box,
        text="옵션 선택",
        font=("맑은 고딕", 12, "bold"),
        bg="#ffffff",
        fg="#111827",
        anchor="w",
    ).pack(fill=tk.X, pady=(0, 6))

    opt_count = len(opt_counts)
    calculated_h = max(64, min(170, opt_count * 38)) if opt_count > 0 else 40
    opt_scroll_wrap = tk.Frame(opt_box, bg="#ffffff")
    opt_scroll_wrap.pack(fill=tk.X)

    opt_canvas = tk.Canvas(
        opt_scroll_wrap, bg="#ffffff", highlightthickness=0, height=calculated_h
    )
    opt_scrollbar = ttk.Scrollbar(
        opt_scroll_wrap, orient=tk.VERTICAL, command=opt_canvas.yview
    )
    opt_list_frame = tk.Frame(opt_canvas, bg="#ffffff")
    opt_list_frame.bind(
        "<Configure>",
        lambda e: opt_canvas.configure(scrollregion=opt_canvas.bbox("all")),
    )
    opt_win = opt_canvas.create_window((0, 0), window=opt_list_frame, anchor="nw")
    opt_canvas.bind(
        "<Configure>", lambda e: opt_canvas.itemconfig(opt_win, width=e.width)
    )
    opt_canvas.configure(yscrollcommand=opt_scrollbar.set)
    opt_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    if opt_count > 4:
        opt_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    # 마우스 휠로 옵션 스크롤
    def on_wheel(event):
        if opt_canvas.bbox("all") is not None:
            opt_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    opt_canvas.bind("<Enter>", lambda e: opt_canvas.bind_all("<MouseWheel>", on_wheel))
    opt_canvas.bind("<Leave>", lambda e: opt_canvas.unbind_all("<MouseWheel>"))
    dialog.bind("<Destroy>", lambda e: opt_canvas.unbind_all("<MouseWheel>"), add="+")

    # 특정 옵션 선택 개수 변경
    def change_opt_count(opt_name, delta):
        new_c = opt_counts[opt_name] + delta
        if new_c < 0:
            return
        opt_counts[opt_name] = new_c
        opt_count_labels[opt_name].config(
            text=str(new_c),
            fg="#2563eb" if new_c > 0 else "#111827",
        )
        refresh_summary_and_total()

    if opt_counts:
        for opt_name in opt_counts:
            opt_price = options_dict.get(opt_name, 0)
            row = tk.Frame(opt_list_frame, bg="#ffffff", pady=3)
            row.pack(fill=tk.X)
            tk.Label(
                row,
                text=opt_name,
                font=("맑은 고딕", 11, "bold"),
                bg="#ffffff",
                fg="#111827",
                anchor="w",
            ).pack(side=tk.LEFT)

            right_grp = tk.Frame(row, bg="#ffffff")
            right_grp.pack(side=tk.RIGHT)
            tk.Label(
                right_grp,
                text=f"+{opt_price:,}원",
                font=("맑은 고딕", 10),
                bg="#ffffff",
                fg="#6b7280",
            ).pack(side=tk.LEFT, padx=(0, 10))
            tk.Button(
                right_grp,
                text="-",
                font=("맑은 고딕", 11, "bold"),
                bg="#e5e7eb",
                fg="#111827",
                relief=tk.FLAT,
                width=3,
                command=lambda n=opt_name: change_opt_count(n, -1),
            ).pack(side=tk.LEFT)
            lbl_cnt = tk.Label(
                right_grp,
                text="0",
                font=("맑은 고딕", 11, "bold"),
                bg="#ffffff",
                fg="#111827",
                width=3,
            )
            lbl_cnt.pack(side=tk.LEFT)
            opt_count_labels[opt_name] = lbl_cnt
            tk.Button(
                right_grp,
                text="+",
                font=("맑은 고딕", 11, "bold"),
                bg="#e5e7eb",
                fg="#111827",
                relief=tk.FLAT,
                width=3,
                command=lambda n=opt_name: change_opt_count(n, 1),
            ).pack(side=tk.LEFT)
    else:
        tk.Label(
            opt_list_frame,
            text="추가 옵션이 없습니다.",
            font=("맑은 고딕", 10),
            bg="#ffffff",
            fg="#6b7280",
            anchor="w",
        ).pack(fill=tk.X, pady=4)

    ttk.Separator(opt_box, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=(6, 6))
    summary_label = tk.Label(
        opt_box,
        text="선택 옵션: 없음",
        font=("맑은 고딕", 10, "bold"),
        bg="#ffffff",
        fg="#111827",
        anchor="w",
        wraplength=370,
        justify=tk.LEFT,
    )
    summary_label.pack(fill=tk.X, pady=(2, 4))

    result = {"data": None}

    # 주문하기 버튼 누르는 경우
    def on_confirm():
        result["data"] = {
            "quantity": qty_var.get(),
            "options": build_selected_options(),
        }
        dialog.destroy()

    tk.Button(
        btn_bar,
        text="취소",
        font=("맑은 고딕", 12, "bold"),
        bg="#d1d5db",
        fg="#111827",
        activebackground="#9ca3af",
        relief=tk.FLAT,
        height=2,
        cursor="hand2",
        command=dialog.destroy,
    ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))

    tk.Button(
        btn_bar,
        text="주문하기",
        font=("맑은 고딕", 12, "bold"),
        bg="#2b7de9",
        fg="#ffffff",
        activebackground="#1d63c2",
        activeforeground="#ffffff",
        relief=tk.FLAT,
        height=2,
        cursor="hand2",
        command=on_confirm,
    ).pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(6, 0))

    if not hide_temp:
        select_temp(temp_var.get())
    else:
        refresh_summary_and_total()

    parent.wait_window(dialog)
    return result["data"]


# 현금 결제 팝업
def ask_cash_payment_dialog(parent, payment_manager, total_price):
    dialog = tk.Toplevel(parent)
    dialog.title("현금 결제")
    center_window(dialog, 440, 460)
    dialog.configure(bg="#f5f6f8")
    dialog.transient(parent)
    dialog.grab_set()

    accumulated = 0
    result = {"paid": False}

    tk.Label(
        dialog,
        text="현금 결제",
        font=("맑은 고딕", 18, "bold"),
        bg="#f5f6f8",
        fg="#111827",
    ).pack(pady=(16, 10))

    summary_card = tk.Frame(
        dialog,
        bg="#ffffff",
        highlightbackground="#d9dfe6",
        highlightthickness=1,
        padx=18,
        pady=14,
    )
    summary_card.pack(fill=tk.X, padx=20, pady=(0, 12))

    # 금액 정보 한줄씩 생성
    def make_stat_row(title, fg_color="#374151", bold=False):
        row = tk.Frame(summary_card, bg="#ffffff")
        row.pack(fill=tk.X, pady=3)
        font_style = ("맑은 고딕", 13, "bold") if bold else ("맑은 고딕", 12)
        tk.Label(row, text=title, font=font_style, bg="#ffffff", fg="#374151").pack(
            side=tk.LEFT
        )
        val_lbl = tk.Label(row, text="0원", font=font_style, bg="#ffffff", fg=fg_color)
        val_lbl.pack(side=tk.RIGHT)
        return val_lbl

    total_val_lbl = make_stat_row("총 결제 금액", fg_color="#111827", bold=True)
    total_val_lbl.config(text=f"{total_price:,}원")
    input_val_lbl = make_stat_row("투입 금액", fg_color="#2b7de9", bold=True)
    remain_val_lbl = make_stat_row("부족 금액", fg_color="#dc2626", bold=True)

    input_card = tk.Frame(
        dialog,
        bg="#ffffff",
        highlightbackground="#d9dfe6",
        highlightthickness=1,
        padx=18,
        pady=12,
    )
    input_card.pack(fill=tk.X, padx=20, pady=(0, 14))

    tk.Label(
        input_card,
        text="투입할 현금 금액",
        font=("맑은 고딕", 11, "bold"),
        bg="#ffffff",
        fg="#111827",
        anchor="w",
    ).pack(fill=tk.X, pady=(0, 6))

    entry_var = tk.StringVar()
    amount_entry = tk.Entry(
        input_card,
        textvariable=entry_var,
        font=("맑은 고딕", 13, "bold"),
        bg="#f9fafb",
        fg="#111827",
        relief=tk.FLAT,
        highlightbackground="#cbd5e1",
        highlightthickness=1,
        justify=tk.RIGHT,
    )
    amount_entry.pack(fill=tk.X, ipady=6, pady=(0, 10))
    amount_entry.focus_set()

    status_lbl = tk.Label(
        input_card,
        text="빠른 버튼으로 금액을 더하거나 직접 입력한 뒤 투입 확인을 누르세요.",
        font=("맑은 고딕", 10),
        bg="#ffffff",
        fg="#6b7280",
        anchor="w",
    )
    status_lbl.pack(fill=tk.X, pady=(0, 8))

    quick_row = tk.Frame(input_card, bg="#ffffff")
    quick_row.pack(fill=tk.X)

    # 금액 표시 계산
    def refresh_amounts():
        input_val_lbl.config(text=f"{accumulated:,}원")
        remain = max(0, total_price - accumulated)
        if remain > 0:
            remain_val_lbl.config(text=f"{remain:,}원", fg="#dc2626")
        else:
            remain_val_lbl.config(text=f"{accumulated - total_price:,}원", fg="#16a34a")

    # 빠른 금액 버튼 누르는 경우
    def add_to_entry(amount):
        raw = entry_var.get().replace(",", "").strip()
        current_val = int(raw) if raw.isdigit() else 0
        new_val = current_val + amount
        entry_var.set(str(new_val))
        status_lbl.config(
            text=f"입력 금액: {new_val:,}원 (투입 확인을 누르면 반영됩니다.)",
            fg="#2b7de9",
        )
        amount_entry.focus_set()
        amount_entry.icursor(tk.END)

    # 현금 결제 취소
    def on_cancel():
        messagebox.showinfo("취소", "현금 결제를 취소했습니다.", parent=parent)
        dialog.destroy()

    # 현금 투입 확인
    def on_submit_entry(event=None):
        nonlocal accumulated
        raw = entry_var.get().replace(",", "").strip()
        if not raw:
            status_lbl.config(text="투입할 금액을 입력해 주세요.", fg="#dc2626")
            return
        try:
            val = int(raw)
        except ValueError:
            status_lbl.config(text="금액은 숫자로 입력해 주세요.", fg="#dc2626")
            return
        if val < 0:
            status_lbl.config(text="금액은 0 이상으로 입력해 주세요.", fg="#dc2626")
            return
        if val == 0:
            on_cancel()
            return

        accumulated += val
        entry_var.set("")
        refresh_amounts()

        if payment_manager.process_payment("cash", total_price, accumulated):
            result["paid"] = True
            messagebox.showinfo(
                "현금 결제 완료",
                f"결제가 완료되었습니다.\n거스름돈: {payment_manager.change:,}원",
                parent=dialog,
            )
            dialog.destroy()
        else:
            status_lbl.config(
                text=f"{total_price - accumulated:,}원이 부족합니다. 추가로 투입해 주세요.",
                fg="#dc2626",
            )

    for amt in (1000, 5000, 10000, 50000):
        tk.Button(
            quick_row,
            text=f"+{amt:,}",
            font=("맑은 고딕", 10, "bold"),
            bg="#eef4fc",
            fg="#2b7de9",
            activebackground="#dbeafe",
            activeforeground="#1d63c2",
            relief=tk.FLAT,
            cursor="hand2",
            command=lambda a=amt: add_to_entry(a),
        ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2, ipady=4)

    amount_entry.bind("<Return>", on_submit_entry)

    btn_bar = tk.Frame(dialog, bg="#f5f6f8")
    btn_bar.pack(side=tk.BOTTOM, fill=tk.X, padx=20, pady=(0, 16))

    tk.Button(
        btn_bar,
        text="취소",
        font=("맑은 고딕", 12, "bold"),
        bg="#e5e7eb",
        fg="#111827",
        activebackground="#d1d5db",
        relief=tk.FLAT,
        height=2,
        cursor="hand2",
        command=on_cancel,
    ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))

    tk.Button(
        btn_bar,
        text="투입 확인",
        font=("맑은 고딕", 12, "bold"),
        bg="#2b7de9",
        fg="#ffffff",
        activebackground="#1d63c2",
        activeforeground="#ffffff",
        relief=tk.FLAT,
        height=2,
        cursor="hand2",
        command=on_submit_entry,
    ).pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(6, 0))

    refresh_amounts()
    parent.wait_window(dialog)
    return result["paid"]


# 주문표/영수증 팝업
def show_document_dialog(
    parent, title, content, min_w=290, max_w=460, min_h=180, max_h=620
):
    lines = (content or "").splitlines()
    line_count = max(1, len(lines))
    max_line_len = max((len(line) for line in lines), default=20)

    calc_w = max(min_w, min(max_w, max_line_len * 8 + 44))
    calc_h = max(min_h, min(max_h, line_count * 19 + 115))

    dialog = tk.Toplevel(parent)
    dialog.title(title)
    center_window(dialog, calc_w, calc_h)
    dialog.configure(bg="#ffffff")
    dialog.transient(parent)
    dialog.grab_set()

    tk.Label(
        dialog,
        text=title,
        font=("맑은 고딕", 14, "bold"),
        bg="#ffffff",
        fg="#111827",
    ).pack(pady=(10, 6))

    text_frame = tk.Frame(
        dialog, bg="#f9fafb", highlightbackground="#d1d5db", highlightthickness=1
    )
    text_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 8))

    text_widget = tk.Text(
        text_frame,
        font=("Consolas", 10),
        bg="#f9fafb",
        fg="#111827",
        relief=tk.FLAT,
        padx=8,
        pady=8,
        wrap=tk.WORD,
        height=line_count,
    )
    scrollbar = ttk.Scrollbar(text_frame, orient=tk.VERTICAL, command=text_widget.yview)
    text_widget.configure(yscrollcommand=scrollbar.set)
    text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    text_widget.insert(tk.END, content)
    text_widget.configure(state=tk.DISABLED)

    tk.Button(
        dialog,
        text="확인",
        font=("맑은 고딕", 11, "bold"),
        bg="#2b7de9",
        fg="#ffffff",
        activebackground="#1d63c2",
        activeforeground="#ffffff",
        relief=tk.FLAT,
        height=2,
        cursor="hand2",
        command=dialog.destroy,
    ).pack(fill=tk.X, padx=12, pady=(0, 10))

    parent.wait_window(dialog)
