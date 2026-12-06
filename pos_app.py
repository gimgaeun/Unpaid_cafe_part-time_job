# 포스기 메인

from collections import Counter
import os
import threading
import tkinter as tk
from tkinter import messagebox, ttk

try:
    from PIL import Image, ImageTk

    HAS_PIL = True
except ImportError:
    HAS_PIL = False

from order_manager import OrderManager
from payment_manager import PaymentManager
from pos_directpay_ui import PosDirectPayUI
from pos_menu_ui import PosMenuUI
from pos_sales_ui import PosSalesUI
from product_manager import VALID_TEMP_TYPES, ProductManager
from sales_manager import SalesManager
from signal_manager import SignalManager


class PosApp:
    def __init__(self, root):
        self.root = root
        self.root.title("카페 포스기 (POS)")
        self.win_w, self.win_h = 1280, 760
        self.center_window(self.root, self.win_w, self.win_h)
        self.root.configure(bg="#f5f6f8")

        self.product_manager = ProductManager()
        self.order_manager = OrderManager()
        self.payment_manager = PaymentManager()
        self.signal_manager = SignalManager()
        self.sales_manager = SalesManager()

        self.products_file = "data/products.csv"
        self.orders_file = "data/orders.csv"
        self.sales_file = "data/sales.csv"
        self.images_dir = "data/images"

        self.active_orders = []
        self.photo_images = []
        self.running = True
        self.reload_lock = threading.Lock()

        self.build_layout()
        self.reload_all_data()
        self.start_signal_check()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    # 창 중앙 배치
    def center_window(self, win, width, height, top_align=False):
        win.update_idletasks()
        screen_w = win.winfo_screenwidth()
        screen_h = win.winfo_screenheight()
        target_h = min(height, max(540, screen_h - 30)) if top_align else height
        pos_x = max(0, (screen_w - width) // 2)
        pos_y = 0 if top_align else max(0, (screen_h - target_h) // 2)
        win.geometry(f"{width}x{target_h}+{pos_x}+{pos_y}")

    # 상품 온도 타입 확인
    def get_temp_type(self, product):
        raw = (getattr(product, "temp_type", "BOTH") or "BOTH").strip().upper()
        return raw if raw in VALID_TEMP_TYPES else "BOTH"

    # 이미지 불러오기
    def load_product_image(self, product_name, width=210, height=185):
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

            self.photo_images.append(tk_img)
            return tk_img
        except Exception:
            return None

    # 카테고리 목록 생성
    def get_category_list(self, include_sold_out=True):
        categories = ["전체"]
        for prod in self.product_manager.products:
            if not include_sold_out and prod.sold_out:
                continue
            if prod.category and prod.category not in categories:
                categories.append(prod.category)
        return categories

    # 카테고리 버튼
    def render_category_buttons(self, bar_widget, categories, selected_cat, on_select):
        for widget in bar_widget.winfo_children():
            widget.destroy()

        for cat in categories:
            is_selected = cat == selected_cat
            tk.Button(
                bar_widget,
                text=cat,
                font=("맑은 고딕", 11, "bold" if is_selected else "normal"),
                bg="#2b7de9" if is_selected else "#ffffff",
                fg="#ffffff" if is_selected else "#1f2937",
                activebackground="#2b7de9",
                activeforeground="#ffffff",
                relief=tk.FLAT,
                highlightbackground="#cbd5e1",
                highlightthickness=1,
                padx=14,
                pady=6,
                cursor="hand2",
                command=lambda c=cat: on_select(c),
            ).pack(side=tk.LEFT, padx=(0, 6))

    # 화면 레이아웃
    def build_layout(self):
        self.main_container = tk.Frame(self.root, bg="#f5f6f8")
        self.main_container.pack(fill=tk.BOTH, expand=True)

        self.main_frame = tk.Frame(self.main_container, bg="#f5f6f8")
        self.build_main_screen()

        self.menu_ui = PosMenuUI(
            parent=self.main_container,
            product_manager=self.product_manager,
            signal_manager=self.signal_manager,
            products_file=self.products_file,
            image_loader=self.load_product_image,
            get_categories_fn=self.get_category_list,
            render_categories_fn=self.render_category_buttons,
            get_temp_type_fn=self.get_temp_type,
            on_back=self.show_main_screen,
        )

        self.sales_ui = PosSalesUI(
            parent=self.main_container,
            root=self.root,
            sales_manager=self.sales_manager,
            order_manager=self.order_manager,
            product_manager=self.product_manager,
            sales_file=self.sales_file,
            products_file=self.products_file,
            on_back=self.show_main_screen,
        )

        self.directpay_ui = PosDirectPayUI(
            parent=self.main_container,
            root=self.root,
            product_manager=self.product_manager,
            order_manager=self.order_manager,
            payment_manager=self.payment_manager,
            signal_manager=self.signal_manager,
            orders_file=self.orders_file,
            sales_file=self.sales_file,
            get_categories_fn=self.get_category_list,
            render_categories_fn=self.render_category_buttons,
            ask_options_fn=self.ask_options_dialog,
            on_back=self.show_main_screen,
            on_order_saved=self.on_direct_order_saved,
        )

        self.show_main_screen()

    # 화면 전환
    def switch_screen(self, target_frame):
        for frame in (
            self.main_frame,
            self.menu_ui.frame,
            self.sales_ui.frame,
            self.directpay_ui.frame,
        ):
            frame.pack_forget()
        target_frame.pack(fill=tk.BOTH, expand=True)

    # 메인 화면 표시
    def show_main_screen(self):
        self.switch_screen(self.main_frame)
        self.active_orders = self.order_manager.load_order(self.orders_file)
        self.render_orders()

    # 메뉴 관리 화면 표시
    def show_menu_screen(self):
        self.switch_screen(self.menu_ui.frame)
        self.product_manager.load_products(self.products_file)
        self.menu_ui.render()

    # 매출 분석 화면 표시
    def show_sales_screen(self):
        self.switch_screen(self.sales_ui.frame)
        self.sales_manager.load_sales(self.sales_file)
        self.sales_ui.render()

    # 직접 결제 화면 표시
    def show_direct_payment_screen(self):
        self.switch_screen(self.directpay_ui.frame)
        self.product_manager.load_products(self.products_file)
        self.directpay_ui.render_products()
        self.directpay_ui.render_cart()

    # 직접 결제 완료 후 실행
    def on_direct_order_saved(self, order_id):
        self.show_main_screen()
        messagebox.showinfo(
            "접수 완료", f"주문번호 #{order_id}번 주문이 추가되었습니다."
        )

    # 메인 화면 UI
    def build_main_screen(self):
        top_bar = tk.Frame(
            self.main_frame,
            bg="#ffffff",
            highlightbackground="#d9dfe6",
            highlightthickness=1,
            padx=20,
            pady=14,
        )
        top_bar.pack(fill=tk.X, padx=16, pady=(14, 10))

        tk.Label(
            top_bar,
            text="포스기 – 대기 주문 현황",
            font=("맑은 고딕", 17, "bold"),
            bg="#ffffff",
            fg="#111827",
        ).pack(side=tk.LEFT)

        self.waiting_count_label = tk.Label(
            top_bar,
            text="대기 주문: 0건",
            font=("맑은 고딕", 13, "bold"),
            bg="#eef4fc",
            fg="#2b7de9",
            padx=12,
            pady=4,
        )
        self.waiting_count_label.pack(side=tk.RIGHT)

        bottom_bar = tk.Frame(
            self.main_frame,
            bg="#ffffff",
            highlightbackground="#d9dfe6",
            highlightthickness=1,
            padx=16,
            pady=12,
        )
        bottom_bar.pack(side=tk.BOTTOM, fill=tk.X, padx=16, pady=(8, 14))

        for text, bg_color, cmd in (
            ("메뉴 관리", "#374151", self.show_menu_screen),
            ("매출 분석", "#0f766e", self.show_sales_screen),
            ("직접 결제", "#2b7de9", self.show_direct_payment_screen),
        ):
            tk.Button(
                bottom_bar,
                text=text,
                font=("맑은 고딕", 13, "bold"),
                bg=bg_color,
                fg="#ffffff",
                activebackground=bg_color,
                activeforeground="#ffffff",
                relief=tk.FLAT,
                height=2,
                cursor="hand2",
                command=cmd,
            ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=6)

        list_wrap = tk.Frame(self.main_frame, bg="#f5f6f8")
        list_wrap.pack(fill=tk.BOTH, expand=True, padx=16, pady=(0, 4))

        self.orders_canvas = tk.Canvas(list_wrap, bg="#f5f6f8", highlightthickness=0)
        orders_scroll = ttk.Scrollbar(
            list_wrap, orient=tk.VERTICAL, command=self.orders_canvas.yview
        )
        self.orders_list_frame = tk.Frame(self.orders_canvas, bg="#f5f6f8")
        self.orders_list_frame.bind(
            "<Configure>",
            lambda e: self.orders_canvas.configure(
                scrollregion=self.orders_canvas.bbox("all")
            ),
        )
        self.orders_canvas_window = self.orders_canvas.create_window(
            (0, 0), window=self.orders_list_frame, anchor="nw"
        )
        self.orders_canvas.bind(
            "<Configure>",
            lambda e: self.orders_canvas.itemconfig(
                self.orders_canvas_window, width=e.width
            ),
        )
        self.orders_canvas.configure(yscrollcommand=orders_scroll.set)
        self.orders_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        orders_scroll.pack(side=tk.RIGHT, fill=tk.Y)

    # 주문 목록 화면
    def render_orders(self):
        for widget in self.orders_list_frame.winfo_children():
            widget.destroy()

        self.waiting_count_label.config(text=f"대기 주문: {len(self.active_orders)}건")

        if not self.active_orders:
            tk.Label(
                self.orders_list_frame,
                text="현재 대기 중인 주문이 없습니다.",
                font=("맑은 고딕", 13),
                bg="#f5f6f8",
                fg="#6b7280",
            ).pack(pady=60)
            return

        for order in self.active_orders:
            card = tk.Frame(
                self.orders_list_frame,
                bg="#ffffff",
                highlightbackground="#d9dfe6",
                highlightthickness=1,
                padx=18,
                pady=14,
            )
            card.pack(fill=tk.X, pady=(0, 10))

            header = tk.Frame(card, bg="#ffffff")
            header.pack(fill=tk.X)
            tk.Label(
                header,
                text=f"주문번호 #{order.order_id}",
                font=("맑은 고딕", 14, "bold"),
                bg="#ffffff",
                fg="#111827",
            ).pack(side=tk.LEFT)
            tk.Label(
                header,
                text=f"주문시간: {order.order_time}",
                font=("맑은 고딕", 10),
                bg="#ffffff",
                fg="#6b7280",
            ).pack(side=tk.LEFT, padx=(14, 0))
            tk.Button(
                header,
                text="완료",
                font=("맑은 고딕", 11, "bold"),
                bg="#16a34a",
                fg="#ffffff",
                activebackground="#15803d",
                activeforeground="#ffffff",
                relief=tk.FLAT,
                padx=16,
                pady=4,
                cursor="hand2",
                command=lambda oid=order.order_id, otime=order.order_time: (
                    self.complete_order_action(oid, otime)
                ),
            ).pack(side=tk.RIGHT)

            ttk.Separator(card, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=8)

            body_row = tk.Frame(card, bg="#ffffff")
            body_row.pack(fill=tk.X)
            items_col = tk.Frame(body_row, bg="#ffffff")
            items_col.pack(side=tk.LEFT, fill=tk.X, expand=True)

            if order.products:
                for prod in order.products:
                    opt_names = [opt["name"] for opt in prod.get("options", [])]
                    opt_str = f"  [{', '.join(opt_names)}]" if opt_names else ""
                    tk.Label(
                        items_col,
                        text=f"• {prod['name']} × {prod['quantity']}{opt_str}",
                        font=("맑은 고딕", 11),
                        bg="#ffffff",
                        fg="#1f2937",
                        anchor="w",
                        justify=tk.LEFT,
                        wraplength=760,
                    ).pack(fill=tk.X, pady=1)
            else:
                tk.Label(
                    items_col,
                    text="• 상품 정보 없음",
                    font=("맑은 고딕", 11),
                    bg="#ffffff",
                    fg="#6b7280",
                    anchor="w",
                ).pack(fill=tk.X)

            tk.Label(
                body_row,
                text=f"{order.total_price:,}원",
                font=("맑은 고딕", 14, "bold"),
                bg="#ffffff",
                fg="#111827",
                anchor="e",
            ).pack(side=tk.RIGHT, padx=(12, 0))

    # 주문 완료 처리
    def complete_order_action(self, order_id, order_time):
        order_date = self.order_manager.extract_date_str(order_time)
        done = self.order_manager.complete_order(
            order_id, self.orders_file, self.sales_file, target_date=order_date
        )
        if not done:
            messagebox.showwarning(
                "완료 처리 실패", f"{order_id}번 주문 완료 처리에 실패했습니다."
            )
            return

        self.active_orders = self.order_manager.load_order(self.orders_file)
        self.render_orders()
        messagebox.showinfo("완료", f"{order_id}번 주문이 완료 처리되었습니다.")

    # 상품 옵션 선택창
    def ask_options_dialog(self, product):
        temp_type = self.get_temp_type(product)
        has_temp = temp_type in ("BOTH", "HOT", "ICE")
        hide_temp = temp_type != "BOTH"
        force_temp = temp_type if temp_type in ("HOT", "ICE") else None

        raw_options = getattr(product, "options", None)
        options_dict = raw_options if isinstance(raw_options, dict) else {}

        dialog = tk.Toplevel(self.root)
        dialog.title("상품 주문")
        self.center_window(dialog, 460, 780 if hide_temp else 820, top_align=True)
        dialog.configure(bg="#ffffff")
        dialog.transient(self.root)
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

        tk_img = self.load_product_image(product.name, width=360, height=200)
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

        # 선택된 옵션 리스트
        def build_selected_options_list():
            result_opts = []
            if force_temp is not None:
                result_opts.append(force_temp)
            elif has_temp:
                result_opts.append(temp_var.get())
            for name, cnt in opt_counts.items():
                if cnt > 0:
                    result_opts.extend([name] * cnt)
            return result_opts

        # 옵션 요악 및 가격 갱신
        def refresh_summary_and_total():
            selected = build_selected_options_list()
            parts = []
            if force_temp is not None:
                parts.append(force_temp)
                add_ons = [opt for opt in selected if opt != force_temp]
            elif has_temp and selected:
                parts.append(selected[0])
                add_ons = selected[1:]
            else:
                add_ons = [opt for opt in selected if opt not in ("HOT", "ICE")]

            if add_ons:
                counts = Counter(add_ons)
                addon_text = ", ".join(
                    f"{name} x{cnt}" if cnt > 1 else name
                    for name, cnt in counts.items()
                )
                parts.append(addon_text)

            summary_label.config(
                text="선택 옵션: " + (", ".join(parts) if parts else "없음")
            )
            unit_price = product.price + sum(
                options_dict.get(opt, 0) for opt in selected
            )
            total_val = unit_price * qty_var.get()
            total_label.config(text=f"총 금액: {total_val:,}원")

        temp_buttons = {}

        # 온도 선택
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
        opt_canvas_window = opt_canvas.create_window(
            (0, 0), window=opt_list_frame, anchor="nw"
        )
        opt_canvas.bind(
            "<Configure>",
            lambda e: opt_canvas.itemconfig(opt_canvas_window, width=e.width),
        )
        opt_canvas.configure(yscrollcommand=opt_scrollbar.set)
        opt_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        if opt_count > 4:
            opt_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 마우스 휠 스크롤
        def on_opt_mousewheel(event):
            if opt_canvas.bbox("all") is not None:
                opt_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        opt_canvas.bind(
            "<Enter>", lambda e: opt_canvas.bind_all("<MouseWheel>", on_opt_mousewheel)
        )
        opt_canvas.bind("<Leave>", lambda e: opt_canvas.unbind_all("<MouseWheel>"))
        dialog.bind(
            "<Destroy>", lambda e: opt_canvas.unbind_all("<MouseWheel>"), add="+"
        )

        # 옵션 수량 변경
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
                "options": build_selected_options_list(),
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

        self.root.wait_window(dialog)
        return result["data"]

    # 전체 데이터 다시 불러오기
    def reload_all_data(self):
        with self.reload_lock:
            self.photo_images.clear()
            self.product_manager.load_products(self.products_file)
            self.active_orders = self.order_manager.load_order(self.orders_file)
            self.sales_manager.load_sales(self.sales_file)
            self.render_orders()
            self.menu_ui.render()
            self.sales_ui.render()
            self.directpay_ui.render_products()
            self.directpay_ui.render_cart()

    # 신호 감지
    def start_signal_check(self):
        current = self.signal_manager.read_signal()
        if current is None:
            self.signal_manager.init_signal()
        else:
            self.signal_manager.last_signal = current

        def on_changed():
            if self.running:
                self.root.after(0, self.reload_all_data)

        threading.Thread(
            target=self.signal_manager.check_signal,
            args=(on_changed,),
            kwargs={"interval": 0.7},
            daemon=True,
        ).start()

    # 종료
    def on_close(self):
        self.running = False
        self.signal_manager.stop()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = PosApp(root)
    root.mainloop()
