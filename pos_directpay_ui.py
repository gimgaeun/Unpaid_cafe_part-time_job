# 포스기 직접 결제 화면

from collections import Counter
from datetime import datetime
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk


class PosDirectPayUI:
    def __init__(
        self,
        parent,
        root,
        product_manager,
        order_manager,
        payment_manager,
        signal_manager,
        orders_file,
        sales_file,
        get_categories_fn,
        render_categories_fn,
        ask_options_fn,
        on_back,
        on_order_saved,
    ):
        self.frame = tk.Frame(parent, bg="#f5f6f8")
        self.root = root
        self.product_manager = product_manager
        self.order_manager = order_manager
        self.payment_manager = payment_manager
        self.signal_manager = signal_manager
        self.orders_file = orders_file
        self.sales_file = sales_file
        self.get_categories = get_categories_fn
        self.render_categories = render_categories_fn
        self.ask_options = ask_options_fn
        self.on_back = on_back
        self.on_order_saved = on_order_saved

        self.selected_category = "전체"
        self.items = []
        self.cart_opt_labels = []
        self.build_ui()

    # 화면 구성
    def build_ui(self):
        top_bar = tk.Frame(
            self.frame,
            bg="#ffffff",
            highlightbackground="#d9dfe6",
            highlightthickness=1,
            padx=20,
            pady=12,
        )
        top_bar.pack(fill=tk.X, padx=16, pady=(14, 10))

        tk.Label(
            top_bar,
            text="포스기 – 직접 결제",
            font=("맑은 고딕", 17, "bold"),
            bg="#ffffff",
            fg="#111827",
        ).pack(side=tk.LEFT)

        tk.Button(
            top_bar,
            text="메인 화면으로",
            font=("맑은 고딕", 11, "bold"),
            bg="#e5e7eb",
            fg="#111827",
            relief=tk.FLAT,
            padx=14,
            pady=6,
            cursor="hand2",
            command=self.on_back,
        ).pack(side=tk.RIGHT)

        body = tk.Frame(self.frame, bg="#f5f6f8")
        body.pack(fill=tk.BOTH, expand=True, padx=14, pady=14)
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, weight=3, uniform="direct_cols", minsize=480)
        body.grid_columnconfigure(1, weight=1, uniform="direct_cols", minsize=240)

        left_box = tk.Frame(
            body,
            bg="#ffffff",
            highlightbackground="#d9dfe6",
            highlightthickness=1,
            padx=14,
            pady=14,
        )
        left_box.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        tk.Label(
            left_box,
            text="판매 가능 상품",
            font=("맑은 고딕", 13, "bold"),
            bg="#ffffff",
            fg="#111827",
            anchor="w",
        ).pack(fill=tk.X, pady=(0, 6))

        self.category_bar = tk.Frame(left_box, bg="#ffffff")
        self.category_bar.pack(fill=tk.X, pady=(0, 8))

        d_prod_wrap = tk.Frame(left_box, bg="#ffffff")
        d_prod_wrap.pack(fill=tk.BOTH, expand=True)

        self.prod_canvas = tk.Canvas(d_prod_wrap, bg="#ffffff", highlightthickness=0)
        d_prod_scroll = ttk.Scrollbar(
            d_prod_wrap, orient=tk.VERTICAL, command=self.prod_canvas.yview
        )
        self.prod_grid = tk.Frame(self.prod_canvas, bg="#ffffff")
        self.prod_grid.bind(
            "<Configure>",
            lambda e: self.prod_canvas.configure(
                scrollregion=self.prod_canvas.bbox("all")
            ),
        )
        self.prod_canvas_win = self.prod_canvas.create_window(
            (0, 0), window=self.prod_grid, anchor="nw"
        )
        self.prod_canvas.bind(
            "<Configure>",
            lambda e: self.prod_canvas.itemconfig(self.prod_canvas_win, width=e.width),
        )
        self.prod_canvas.configure(yscrollcommand=d_prod_scroll.set)
        self.prod_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        d_prod_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # 마우스 휠 스크롤
        def on_mousewheel(event):
            req_h = self.prod_grid.winfo_reqheight()
            can_h = self.prod_canvas.winfo_height()
            if req_h <= can_h:
                self.prod_canvas.yview_moveto(0.0)
                return
            step = int(-1 * (event.delta / 120))
            if step == 0 and event.delta != 0:
                step = -1 if event.delta > 0 else 1
            self.prod_canvas.yview_scroll(step, "units")

        self.prod_canvas.bind(
            "<Enter>",
            lambda e: self.prod_canvas.bind_all("<MouseWheel>", on_mousewheel),
        )
        self.prod_canvas.bind(
            "<Leave>", lambda e: self.prod_canvas.unbind_all("<MouseWheel>")
        )

        right_box = tk.Frame(
            body,
            bg="#ffffff",
            highlightbackground="#d9dfe6",
            highlightthickness=1,
        )
        right_box.grid(row=0, column=1, sticky="nsew", padx=(8, 0))

        tk.Label(
            right_box,
            text="직접 결제 내역",
            font=("맑은 고딕", 15, "bold"),
            bg="#ffffff",
            fg="#1f2937",
            anchor="w",
        ).pack(fill=tk.X, padx=16, pady=(16, 10))
        ttk.Separator(right_box, orient=tk.HORIZONTAL).pack(fill=tk.X, padx=12)

        d_cart_wrap = tk.Frame(right_box, bg="#ffffff")
        d_cart_wrap.pack(fill=tk.BOTH, expand=True, padx=12, pady=8)

        self.cart_canvas = tk.Canvas(d_cart_wrap, bg="#ffffff", highlightthickness=0)
        d_cart_scroll = ttk.Scrollbar(
            d_cart_wrap, orient=tk.VERTICAL, command=self.cart_canvas.yview
        )
        self.cart_list = tk.Frame(self.cart_canvas, bg="#ffffff")
        self.cart_list.bind(
            "<Configure>",
            lambda e: self.cart_canvas.configure(
                scrollregion=self.cart_canvas.bbox("all")
            ),
        )
        self.cart_canvas_win = self.cart_canvas.create_window(
            (0, 0), window=self.cart_list, anchor="nw"
        )
        self.cart_canvas.bind("<Configure>", self.on_cart_configure)
        self.cart_canvas.configure(yscrollcommand=d_cart_scroll.set)
        self.cart_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        d_cart_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        ttk.Separator(right_box, orient=tk.HORIZONTAL).pack(fill=tk.X, padx=12)

        bottom_panel = tk.Frame(right_box, bg="#ffffff")
        bottom_panel.pack(fill=tk.X, padx=16, pady=14)

        total_row = tk.Frame(bottom_panel, bg="#ffffff")
        total_row.pack(fill=tk.X, pady=(0, 12))
        tk.Label(
            total_row,
            text="합계",
            font=("맑은 고딕", 13),
            bg="#ffffff",
            fg="#374151",
        ).pack(side=tk.LEFT)
        self.total_label = tk.Label(
            total_row,
            text="0원",
            font=("맑은 고딕", 16, "bold"),
            bg="#ffffff",
            fg="#111827",
        )
        self.total_label.pack(side=tk.RIGHT)

        pay_btn_row = tk.Frame(bottom_panel, bg="#ffffff")
        pay_btn_row.pack(fill=tk.X)
        for text, bg_color, active_bg, method, padx in (
            ("현금 결제", "#16a34a", "#15803d", "cash", (0, 4)),
            ("카드 결제", "#2b7de9", "#1d63c2", "card", (4, 0)),
        ):
            tk.Button(
                pay_btn_row,
                text=text,
                font=("맑은 고딕", 12, "bold"),
                bg=bg_color,
                fg="#ffffff",
                activebackground=active_bg,
                activeforeground="#ffffff",
                relief=tk.FLAT,
                height=2,
                cursor="hand2",
                command=lambda m=method: self.process_pay(m),
            ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=padx)

    # 장바구니 canvas 크기가 변경되는 경우
    def on_cart_configure(self, event):
        self.cart_canvas.itemconfig(self.cart_canvas_win, width=event.width)
        wrap_w = max(140, event.width - 20)
        for lbl in self.cart_opt_labels:
            if lbl.winfo_exists():
                lbl.config(wraplength=wrap_w)

    # 카테고리를 선택하는 경우
    def select_category(self, category):
        self.selected_category = category
        self.render_products()
        if self.prod_canvas.winfo_exists():
            self.prod_canvas.yview_moveto(0.0)

    # 상품 목록 표시
    def render_products(self):
        categories = self.get_categories(include_sold_out=False)
        if self.selected_category not in categories:
            self.selected_category = "전체"

        self.render_categories(
            self.category_bar, categories, self.selected_category, self.select_category
        )

        for widget in self.prod_grid.winfo_children():
            widget.destroy()

        max_rows = self.prod_grid.grid_size()[1]
        for r_idx in range(max_rows):
            self.prod_grid.grid_rowconfigure(r_idx, weight=0, minsize=0)

        category_products = self.product_manager.filter_category(self.selected_category)
        available = sorted(
            [p for p in category_products if not p.sold_out], key=lambda p: p.price
        )

        cols = 3
        for c_idx in range(cols):
            self.prod_grid.grid_columnconfigure(c_idx, weight=1, uniform="dprod")

        if not available:
            tk.Label(
                self.prod_grid,
                text="선택한 카테고리에 주문 가능한 상품이 없습니다.",
                font=("맑은 고딕", 12),
                bg="#ffffff",
                fg="#6b7280",
            ).grid(row=0, column=0, columnspan=cols, pady=40, sticky="ew")
        else:
            for idx, prod in enumerate(available):
                r, c = divmod(idx, cols)
                card = tk.Frame(
                    self.prod_grid,
                    bg="#f9fafb",
                    highlightbackground="#e5e7eb",
                    highlightthickness=1,
                    padx=10,
                    pady=10,
                )
                card.grid(row=r, column=c, padx=6, pady=6, sticky="ew")
                tk.Label(
                    card,
                    text=prod.name,
                    font=("맑은 고딕", 11, "bold"),
                    bg="#f9fafb",
                    fg="#111827",
                    anchor="w",
                ).pack(fill=tk.X)
                tk.Label(
                    card,
                    text=f"{prod.price:,}원",
                    font=("맑은 고딕", 10),
                    bg="#f9fafb",
                    fg="#4b5563",
                    anchor="w",
                ).pack(fill=tk.X, pady=(2, 8))
                tk.Button(
                    card,
                    text="추가",
                    font=("맑은 고딕", 10, "bold"),
                    bg="#2b7de9",
                    fg="#ffffff",
                    relief=tk.FLAT,
                    cursor="hand2",
                    command=lambda p=prod: self.add_item(p),
                ).pack(fill=tk.X)

        if self.prod_canvas.winfo_exists():
            self.prod_grid.update_idletasks()
            req_w = max(1, self.prod_grid.winfo_reqwidth())
            req_h = max(1, self.prod_grid.winfo_reqheight())
            can_h = max(1, self.prod_canvas.winfo_height())
            self.prod_canvas.configure(scrollregion=(0, 0, req_w, max(req_h, can_h)))
            self.prod_canvas.yview_moveto(0.0)

    # 상품 장바구니 추가
    def add_item(self, product):
        order_result = self.ask_options(product)
        if order_result is None:
            return

        qty = order_result["quantity"]
        opts = order_result["options"]

        if not self.order_manager.check_order_limit(self.items, qty):
            messagebox.showwarning(
                "주문 제한", "주문 수량 제한(1~10개, 총 50개)을 확인해 주세요."
            )
            return

        for item in self.items:
            if item["product"].name == product.name and item["options"] == opts:
                if not self.order_manager.check_order_limit(
                    [i for i in self.items if i is not item], item["quantity"] + qty
                ):
                    messagebox.showwarning(
                        "주문 제한", "주문 수량 제한(1~10개, 총 50개)을 확인해 주세요."
                    )
                    return
                item["quantity"] += qty
                self.render_cart()
                return

        self.items.append({"product": product, "quantity": qty, "options": opts})
        self.render_cart()

    # 장바구니 상품 수량 변경
    def change_item_qty(self, index, delta):
        if not (0 <= index < len(self.items)):
            return
        new_qty = self.items[index]["quantity"] + delta
        if new_qty < 1:
            return
        if not self.order_manager.check_order_limit(
            [i for idx, i in enumerate(self.items) if idx != index], new_qty
        ):
            messagebox.showwarning(
                "주문 제한", "주문 수량 제한(1~10개, 총 50개)을 확인해 주세요."
            )
            return
        self.items[index]["quantity"] = new_qty
        self.render_cart()

    # 장바구니 상품 삭제
    def remove_item(self, index):
        if 0 <= index < len(self.items):
            del self.items[index]
            self.render_cart()

    # 장바구니 표시
    def render_cart(self):
        for widget in self.cart_list.winfo_children():
            widget.destroy()
        self.cart_opt_labels = []

        if not self.items:
            tk.Label(
                self.cart_list,
                text="담긴 상품이 없습니다.",
                font=("맑은 고딕", 11),
                bg="#ffffff",
                fg="#6b7280",
            ).pack(pady=30)
            self.total_label.config(text="0원")
            return

        self.root.update_idletasks()
        canvas_w = self.cart_canvas.winfo_width()
        if canvas_w <= 1:
            canvas_w = max(200, self.cart_list.winfo_reqwidth())
        current_w = max(140, canvas_w - 20)

        for idx, item in enumerate(self.items):
            product = item["product"]
            qty = item["quantity"]
            opts = item["options"]

            row = tk.Frame(self.cart_list, bg="#ffffff", pady=6)
            row.pack(fill=tk.X)

            top = tk.Frame(row, bg="#ffffff")
            top.pack(fill=tk.X)
            tk.Label(
                top,
                text=product.name,
                font=("맑은 고딕", 12),
                bg="#ffffff",
                fg="#111827",
                anchor="w",
            ).pack(side=tk.LEFT)
            tk.Label(
                top,
                text=f"× {qty}",
                font=("맑은 고딕", 12),
                bg="#ffffff",
                fg="#374151",
            ).pack(side=tk.RIGHT)

            if opts:
                opt_counter = Counter(opts)
                formatted_opts = ", ".join(
                    f"{name} x{cnt}" if cnt > 1 else name
                    for name, cnt in opt_counter.items()
                )
                opt_lbl = tk.Label(
                    row,
                    text="옵션: " + formatted_opts,
                    font=("맑은 고딕", 10),
                    bg="#ffffff",
                    fg="#6b7280",
                    anchor="w",
                    justify=tk.LEFT,
                    wraplength=current_w,
                )
                opt_lbl.pack(fill=tk.X, pady=(2, 0))
                self.cart_opt_labels.append(opt_lbl)

            ctrl = tk.Frame(row, bg="#ffffff")
            ctrl.pack(fill=tk.X, pady=(6, 0))
            tk.Button(
                ctrl,
                text="-",
                width=3,
                command=lambda i=idx: self.change_item_qty(i, -1),
            ).pack(side=tk.LEFT, padx=(0, 4))
            tk.Button(
                ctrl,
                text="+",
                width=3,
                command=lambda i=idx: self.change_item_qty(i, 1),
            ).pack(side=tk.LEFT, padx=(0, 8))
            tk.Button(
                ctrl, text="삭제", width=5, command=lambda i=idx: self.remove_item(i)
            ).pack(side=tk.RIGHT)

            ttk.Separator(self.cart_list, orient=tk.HORIZONTAL).pack(
                fill=tk.X, pady=(6, 0)
            )

        total = self.payment_manager.calculate_total(self.items)
        self.total_label.config(text=f"{total:,}원")

    # 결제 처리
    def process_pay(self, method):
        if not self.items:
            messagebox.showinfo("안내", "선택한 상품이 없습니다.")
            return

        total_price = self.payment_manager.calculate_total(self.items)
        self.payment_manager.total_price = total_price

        if method == "card":
            if not self.payment_manager.process_payment("card", total_price):
                messagebox.showerror("결제 실패", "카드 결제에 실패했습니다.")
                return
        else:
            raw_cash = simpledialog.askstring(
                "직접 현금 결제",
                f"총 결제 금액: {total_price:,}원\n투입할 현금 금액을 입력하세요:",
                parent=self.root,
            )
            if raw_cash is None:
                return
            try:
                cash_val = int(raw_cash.replace(",", "").strip())
            except ValueError:
                messagebox.showwarning("입력 오류", "금액은 숫자로 입력해 주세요.")
                return
            if not self.payment_manager.process_payment("cash", total_price, cash_val):
                messagebox.showwarning(
                    "금액 부족", f"{max(0, total_price - cash_val):,}원이 부족합니다."
                )
                return
            messagebox.showinfo(
                "현금 결제 완료",
                f"결제가 완료되었습니다.\n거스름돈: {self.payment_manager.change:,}원",
            )

        self.order_manager.load_order(self.orders_file)
        order_id = self.order_manager.get_next_order_id(
            self.orders_file, self.sales_file
        )
        order_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        products_text = self.order_manager.make_products_text(self.items)
        self.order_manager.create_order(
            order_id, order_time, products_text, total_price
        )
        if not self.order_manager.save_orders(
            self.orders_file, self.order_manager.orders, retries=3
        ):
            messagebox.showerror("저장 오류", "주문 저장에 실패했습니다.")
            return

        self.signal_manager.update_signal()
        self.items.clear()
        self.on_order_saved(order_id)
