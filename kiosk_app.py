from collections import Counter
from datetime import datetime
import threading
import tkinter as tk
from tkinter import messagebox, ttk

from kiosk_dialogs import (
    KioskImageStore,
    ask_cash_payment_dialog,
    ask_options_dialog,
    center_window,
    show_document_dialog,
)
from models import Order, OrderItem
from option_manager import OptionManager
from order_manager import OrderManager
from payment_manager import PaymentManager
from product_manager import ProductManager
from receipt_manager import ReceiptManager
from signal_manager import SignalManager


class KioskApp:
    def __init__(self, root):
        self.root = root
        self.root.title("카페 키오스크")
        center_window(self.root, 1250, 720)
        self.root.configure(bg="#f5f6f8")

        self.product_manager = ProductManager()
        self.order_manager = OrderManager()
        self.payment_manager = PaymentManager()
        self.receipt_manager = ReceiptManager()
        self.signal_manager = SignalManager()
        self.option_manager = OptionManager()
        self.image_store = KioskImageStore("data/images")

        self.products_file = "data/products.csv"
        self.orders_file = "data/orders.csv"
        self.sales_file = "data/sales.csv"

        self.selected_category = "전체"
        self.order_items = []
        self.cart_opt_labels = []
        self.running = True

        self.build_layout()
        self.reload_products_and_ui()
        self.start_signal_check()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    # 화면 레이아웃
    def build_layout(self):
        self.main_container = tk.Frame(self.root, bg="#f5f6f8")
        self.main_container.pack(fill=tk.BOTH, expand=True)

        self.order_frame = tk.Frame(self.main_container, bg="#f5f6f8")
        self.order_frame.pack(fill=tk.BOTH, expand=True)
        self.order_frame.grid_rowconfigure(0, weight=1)
        self.order_frame.grid_columnconfigure(
            0, weight=3, uniform="main_cols", minsize=480
        )
        self.order_frame.grid_columnconfigure(
            1, weight=1, uniform="main_cols", minsize=240
        )

        left_frame = tk.Frame(self.order_frame, bg="#f5f6f8")
        left_frame.grid(row=0, column=0, sticky="nsew", padx=(14, 8), pady=14)

        cat_outer = tk.Frame(left_frame, bg="#f5f6f8")
        cat_outer.pack(fill=tk.X, pady=(0, 12))
        self.cat_canvas = tk.Canvas(
            cat_outer, bg="#f5f6f8", highlightthickness=0, height=52
        )
        self.cat_h_scroll = ttk.Scrollbar(
            cat_outer, orient=tk.HORIZONTAL, command=self.cat_canvas.xview
        )
        self.category_bar = tk.Frame(self.cat_canvas, bg="#f5f6f8")
        self.cat_canvas_window = self.cat_canvas.create_window(
            (0, 0), window=self.category_bar, anchor="nw"
        )
        self.category_bar.bind("<Configure>", lambda e: self.sync_category_bar())
        self.cat_canvas.bind("<Configure>", lambda e: self.sync_category_bar())
        self.cat_canvas.configure(xscrollcommand=self.cat_h_scroll.set)
        self.cat_canvas.pack(fill=tk.X)

        product_canvas_wrap = tk.Frame(left_frame, bg="#f5f6f8")
        product_canvas_wrap.pack(fill=tk.BOTH, expand=True)
        self.product_canvas = tk.Canvas(
            product_canvas_wrap, bg="#f5f6f8", highlightthickness=0
        )
        scrollbar = ttk.Scrollbar(
            product_canvas_wrap, orient=tk.VERTICAL, command=self.product_canvas.yview
        )
        self.product_grid_frame = tk.Frame(self.product_canvas, bg="#f5f6f8")
        self.product_grid_frame.bind(
            "<Configure>",
            lambda e: self.product_canvas.configure(
                scrollregion=self.product_canvas.bbox("all")
            ),
        )
        self.canvas_window = self.product_canvas.create_window(
            (0, 0), window=self.product_grid_frame, anchor="nw"
        )
        self.product_canvas.bind(
            "<Configure>",
            lambda e: self.product_canvas.itemconfig(self.canvas_window, width=e.width),
        )
        self.product_canvas.configure(yscrollcommand=scrollbar.set)
        self.product_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        right_frame = tk.Frame(
            self.order_frame,
            bg="#ffffff",
            highlightbackground="#d9dfe6",
            highlightthickness=1,
        )
        right_frame.grid(row=0, column=1, sticky="nsew", padx=(8, 14), pady=14)

        tk.Label(
            right_frame,
            text="주문 목록",
            font=("맑은 고딕", 15, "bold"),
            bg="#ffffff",
            fg="#1f2937",
            anchor="w",
        ).pack(fill=tk.X, padx=16, pady=(16, 10))
        ttk.Separator(right_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, padx=12)

        cart_wrap = tk.Frame(right_frame, bg="#ffffff")
        cart_wrap.pack(fill=tk.BOTH, expand=True, padx=12, pady=8)
        self.cart_canvas = tk.Canvas(cart_wrap, bg="#ffffff", highlightthickness=0)
        cart_scroll = ttk.Scrollbar(
            cart_wrap, orient=tk.VERTICAL, command=self.cart_canvas.yview
        )
        self.cart_items_frame = tk.Frame(self.cart_canvas, bg="#ffffff")
        self.cart_items_frame.bind(
            "<Configure>",
            lambda e: self.cart_canvas.configure(
                scrollregion=self.cart_canvas.bbox("all")
            ),
        )
        self.cart_canvas_window = self.cart_canvas.create_window(
            (0, 0), window=self.cart_items_frame, anchor="nw"
        )
        self.cart_canvas.bind("<Configure>", self.on_cart_canvas_configure)
        self.cart_canvas.configure(yscrollcommand=cart_scroll.set)
        self.cart_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        cart_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        ttk.Separator(right_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, padx=12)

        bottom_panel = tk.Frame(right_frame, bg="#ffffff")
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

        tk.Button(
            bottom_panel,
            text="결제하기",
            font=("맑은 고딕", 13, "bold"),
            bg="#2b7de9",
            fg="#ffffff",
            activebackground="#1d63c2",
            activeforeground="#ffffff",
            relief=tk.FLAT,
            height=2,
            cursor="hand2",
            command=self.open_payment_screen,
        ).pack(fill=tk.X)

        self.payment_frame = tk.Frame(self.main_container, bg="#f3f4f6")
        self.build_payment_screen()

    # 카테고리 크기, 스크롤바
    def sync_category_bar(self):
        self.category_bar.update_idletasks()
        req_w = max(1, self.category_bar.winfo_reqwidth())
        req_h = max(46, self.category_bar.winfo_reqheight() + 4)
        canvas_w = max(1, self.cat_canvas.winfo_width())
        win_w = max(req_w, canvas_w)
        self.cat_canvas.configure(height=req_h, scrollregion=(0, 0, win_w, req_h))
        self.cat_canvas.itemconfig(self.cat_canvas_window, width=win_w, height=req_h)

        if req_w > canvas_w + 4:
            if not self.cat_h_scroll.winfo_ismapped():
                self.cat_h_scroll.pack(fill=tk.X, pady=(4, 0))
        elif self.cat_h_scroll.winfo_ismapped():
            self.cat_h_scroll.pack_forget()

    # 장바구니 canvas 크기 변경하는 경우
    def on_cart_canvas_configure(self, event):
        self.cart_canvas.itemconfig(self.cart_canvas_window, width=event.width)
        wrap_w = max(140, event.width - 20)
        for lbl in self.cart_opt_labels:
            if lbl.winfo_exists():
                lbl.config(wraplength=wrap_w)

    # 결제 화면
    def build_payment_screen(self):
        center_box = tk.Frame(self.payment_frame, bg="#f3f4f6")
        center_box.place(relx=0.5, rely=0.45, anchor="center")

        tk.Label(
            center_box,
            text="결제 방법을 선택해 주세요",
            font=("맑은 고딕", 20, "bold"),
            bg="#f3f4f6",
            fg="#1f2937",
        ).pack(pady=(0, 32))

        btn_row = tk.Frame(center_box, bg="#f3f4f6")
        btn_row.pack()
        for text, method in (("현금 결제", "cash"), ("카드 결제", "card")):
            tk.Button(
                btn_row,
                text=text,
                font=("맑은 고딕", 18, "bold"),
                bg="#ffffff",
                fg="#2b7de9",
                activebackground="#eef4fc",
                activeforeground="#1d63c2",
                highlightbackground="#2b7de9",
                highlightthickness=1,
                width=18,
                height=5,
                cursor="hand2",
                command=lambda m=method: self.handle_payment(m),
            ).pack(side=tk.LEFT, padx=16)

        back_bar = tk.Frame(self.payment_frame, bg="#f3f4f6")
        back_bar.pack(side=tk.BOTTOM, fill=tk.X, padx=24, pady=20)
        tk.Button(
            back_bar,
            text="뒤로가기",
            font=("맑은 고딕", 12),
            bg="#ffffff",
            fg="#1f2937",
            activebackground="#e5e7eb",
            highlightbackground="#cbd5e1",
            highlightthickness=1,
            width=12,
            height=2,
            cursor="hand2",
            command=self.show_order_screen,
        ).pack(side=tk.RIGHT)

    # 신호 확인
    def start_signal_check(self):
        current = self.signal_manager.read_signal()
        if current is None:
            self.signal_manager.init_signal()
        else:
            self.signal_manager.last_signal = current

        def on_changed():
            if self.running:
                self.root.after(0, self.reload_products_and_ui)

        threading.Thread(
            target=self.signal_manager.check_signal,
            args=(on_changed,),
            kwargs={"interval": 0.7},
            daemon=True,
        ).start()

    # 상품 정보, 화면 새로고침
    def reload_products_and_ui(self):
        self.image_store.clear()
        self.product_manager.load_products(self.products_file)
        self.render_categories()
        self.render_products()
        self.render_cart()

    # 카테고리 버튼
    def render_categories(self):
        for widget in self.category_bar.winfo_children():
            widget.destroy()

        categories = ["전체"]
        for product in self.product_manager.products:
            if product.category not in categories:
                categories.append(product.category)

        if self.selected_category not in categories:
            self.selected_category = "전체"

        for cat in categories:
            is_selected = cat == self.selected_category
            tk.Button(
                self.category_bar,
                text=cat,
                font=("맑은 고딕", 12, "bold" if is_selected else "normal"),
                bg="#2b7de9" if is_selected else "#ffffff",
                fg="#ffffff" if is_selected else "#1f2937",
                activebackground="#2b7de9",
                activeforeground="#ffffff",
                relief=tk.FLAT,
                highlightbackground="#cbd5e1",
                highlightthickness=1,
                padx=18,
                pady=8,
                cursor="hand2",
                command=lambda c=cat: self.select_category(c),
            ).pack(side=tk.LEFT, padx=(0, 8))

        self.sync_category_bar()

    # 카테고리 선택하는 경우
    def select_category(self, category):
        self.selected_category = category
        self.render_categories()
        self.render_products()
        self.product_canvas.yview_moveto(0.0)

    # 상품 화면 표시
    def render_products(self):
        for widget in self.product_grid_frame.winfo_children():
            widget.destroy()

        products = sorted(
            self.product_manager.filter_category(self.selected_category),
            key=lambda p: p.price,
        )
        if not products:
            tk.Label(
                self.product_grid_frame,
                text="표시할 상품이 없습니다.",
                font=("맑은 고딕", 13),
                bg="#f5f6f8",
                fg="#6b7280",
            ).pack(pady=40)
            self.product_canvas.yview_moveto(0.0)
            return

        cols = 4
        for idx, product in enumerate(products):
            row, col = divmod(idx, cols)
            card = tk.Frame(
                self.product_grid_frame,
                bg="#ffffff",
                highlightbackground="#e5e7eb",
                highlightthickness=1,
                padx=10,
                pady=10,
            )
            card.grid(row=row, column=col, padx=6, pady=6, sticky="nsew")
            self.product_grid_frame.grid_columnconfigure(col, weight=1, uniform="prod")

            img_box = tk.Frame(card, bg="#ffffff", height=195)
            img_box.pack(fill=tk.X)
            img_box.pack_propagate(False)

            tk_img = self.image_store.load(product.name, width=210, height=185)
            if tk_img is not None:
                img_label = tk.Label(img_box, image=tk_img, bg="#ffffff")
                img_label.image = tk_img
                img_label.place(relx=0.5, rely=0.5, anchor="center")
            else:
                tk.Label(
                    img_box,
                    text="음식 이미지",
                    font=("맑은 고딕", 11),
                    bg="#ffffff",
                    fg="#6b7280",
                ).place(relx=0.5, rely=0.5, anchor="center")

            tk.Label(
                card,
                text=product.name,
                font=("맑은 고딕", 12, "bold"),
                bg="#ffffff",
                fg="#111827",
                anchor="w",
            ).pack(fill=tk.X, pady=(10, 2))

            price_text = "품절" if product.sold_out else f"{product.price:,}원"
            tk.Label(
                card,
                text=price_text,
                font=("맑은 고딕", 11, "bold"),
                bg="#ffffff",
                fg="#dc2626" if product.sold_out else "#374151",
                anchor="w",
            ).pack(fill=tk.X, pady=(0, 8))

            btn_text = "품절" if product.sold_out else "주문하기"
            btn_bg = "#9ca3af" if product.sold_out else "#2b7de9"
            tk.Button(
                card,
                text=btn_text,
                font=("맑은 고딕", 11, "bold"),
                bg=btn_bg,
                fg="#ffffff",
                activebackground=btn_bg,
                activeforeground="#ffffff",
                relief=tk.FLAT,
                state=tk.DISABLED if product.sold_out else tk.NORMAL,
                cursor="hand2" if not product.sold_out else "arrow",
                command=lambda p=product: self.on_click_order_product(p),
            ).pack(fill=tk.X, ipady=4)

        self.product_grid_frame.update_idletasks()
        self.product_canvas.configure(scrollregion=self.product_canvas.bbox("all"))
        self.product_canvas.yview_moveto(0.0)

    # 주문하기 버튼 누르는 경우
    def on_click_order_product(self, product):
        if product.sold_out:
            messagebox.showwarning("품절", f"{product.name}은(는) 현재 품절입니다.")
            return

        order_result = ask_options_dialog(self.root, product, self.image_store)
        if order_result is None:
            return

        quantity = order_result["quantity"]
        selected_options = order_result["options"]

        if not self.order_manager.check_order_limit(self.order_items, quantity):
            messagebox.showwarning("주문 제한", "주문 수량 제한을 초과했습니다.")
            return

        for item in self.order_items:
            if (
                item["product"].name == product.name
                and item["options"] == selected_options
            ):
                if not self.order_manager.check_order_limit(
                    [i for i in self.order_items if i is not item],
                    item["quantity"] + quantity,
                ):
                    messagebox.showwarning(
                        "주문 제한", "주문 수량 제한을 초과했습니다."
                    )
                    return
                item["quantity"] += quantity
                self.render_cart()
                return

        self.order_items.append(
            {"product": product, "quantity": quantity, "options": selected_options}
        )
        self.render_cart()

    # 장바구니 수량 변경
    def change_item_quantity(self, index, delta):
        if not (0 <= index < len(self.order_items)):
            return
        new_qty = self.order_items[index]["quantity"] + delta
        if new_qty < 1:
            return
        if not self.order_manager.check_order_limit(
            [i for idx, i in enumerate(self.order_items) if idx != index], new_qty
        ):
            messagebox.showwarning("주문 제한", "주문 수량 제한을 초과했습니다.")
            return
        self.order_items[index]["quantity"] = new_qty
        self.render_cart()

    # 장바구니 상품 삭제
    def remove_item(self, index):
        if 0 <= index < len(self.order_items):
            del self.order_items[index]
            self.render_cart()

    # 장바구니 화면 표시
    def render_cart(self):
        for widget in self.cart_items_frame.winfo_children():
            widget.destroy()
        self.cart_opt_labels = []

        if not self.order_items:
            tk.Label(
                self.cart_items_frame,
                text="담긴 상품이 없습니다.",
                font=("맑은 고딕", 11),
                bg="#ffffff",
                fg="#6b7280",
            ).pack(pady=30)
            self.total_label.config(text="0원")
            return

        current_w = max(140, self.cart_canvas.winfo_width() - 20)
        for idx, item in enumerate(self.order_items):
            product = item["product"]
            qty = item["quantity"]
            opts = item["options"]

            row = tk.Frame(self.cart_items_frame, bg="#ffffff", pady=6)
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
                opt_lbl = tk.Label(
                    row,
                    text="옵션: " + self.option_manager.format_options_summary(opts),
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
                command=lambda i=idx: self.change_item_quantity(i, -1),
            ).pack(side=tk.LEFT, padx=(0, 4))
            tk.Button(
                ctrl,
                text="+",
                width=3,
                command=lambda i=idx: self.change_item_quantity(i, 1),
            ).pack(side=tk.LEFT, padx=(0, 8))
            tk.Button(
                ctrl,
                text="삭제",
                width=5,
                command=lambda i=idx: self.remove_item(i),
            ).pack(side=tk.RIGHT)

            ttk.Separator(self.cart_items_frame, orient=tk.HORIZONTAL).pack(
                fill=tk.X, pady=(6, 0)
            )

        total = self.payment_manager.calculate_total(self.order_items)
        self.total_label.config(text=f"{total:,}원")

    # 결제 화면
    def open_payment_screen(self):
        if not self.order_items:
            messagebox.showinfo("안내", "장바구니가 비어 있습니다.")
            return
        self.order_frame.pack_forget()
        self.payment_frame.pack(fill=tk.BOTH, expand=True)

    # 결제 화면 -> 주문 화면
    def show_order_screen(self):
        self.payment_frame.pack_forget()
        self.order_frame.pack(fill=tk.BOTH, expand=True)
        self.render_cart()

    # 결제 방법
    def handle_payment(self, method):
        total_price = self.payment_manager.calculate_total(self.order_items)
        self.payment_manager.total_price = total_price

        if method == "card":
            if not self.payment_manager.process_payment("card", total_price):
                messagebox.showerror("결제 실패", "카드 결제에 실패했습니다.")
                return
        elif method == "cash":
            if not ask_cash_payment_dialog(
                self.root, self.payment_manager, total_price
            ):
                return
        else:
            return

        self.finalize_order(total_price, method)

    # 결제 완료 주문 저장
    def finalize_order(self, total_price, payment_method):
        self.order_manager.load_order(self.orders_file)
        order_id = self.order_manager.get_next_order_id(
            self.orders_file, self.sales_file
        )
        order_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        products_text = self.order_manager.make_products_text(self.order_items)
        self.order_manager.create_order(
            order_id, order_time, products_text, total_price
        )

        saved = self.order_manager.save_orders(
            self.orders_file, self.order_manager.orders, retries=3
        )
        receipt_items = [
            OrderItem(item["product"], item["quantity"], list(item["options"]))
            for item in self.order_items
        ]
        receipt_order = Order(order_id, order_time, receipt_items, total_price)
        order_slip_text = self.receipt_manager.make_order_slip(receipt_order)

        if not saved:
            self.receipt_manager.print_order_slip(receipt_order)
            show_document_dialog(self.root, "주문표", order_slip_text)
            messagebox.showerror(
                "저장 오류",
                "주문 저장에 실패했습니다. 주문표가 출력되었으니 포스기 직원에게 직접 문의해 주세요.",
            )
            self.order_items.clear()
            self.show_order_screen()
            return

        self.signal_manager.update_signal()
        self.receipt_manager.print_order_slip(receipt_order)
        try:
            self.receipt_manager.save_order_slip_txt(receipt_order)
        except OSError:
            pass

        show_document_dialog(self.root, "주문표", order_slip_text)

        if messagebox.askyesno("영수증", "영수증을 받으시겠습니까?"):
            change = self.payment_manager.change if payment_method == "cash" else None
            receipt_text = self.receipt_manager.make_receipt(
                receipt_order, payment_method=payment_method, change=change
            )
            self.receipt_manager.print_recipt(
                receipt_order, payment_method=payment_method, change=change
            )
            try:
                self.receipt_manager.save_receipt_txt(
                    receipt_order, payment_method=payment_method, change=change
                )
            except OSError:
                pass
            show_document_dialog(self.root, "영수증", receipt_text)

        self.order_items.clear()
        messagebox.showinfo(
            "주문 접수", f"주문번호 {order_id}번 주문이 접수되었습니다."
        )
        self.show_order_screen()

    # 프로그램 종료
    def on_close(self):
        self.running = False
        self.signal_manager.stop()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = KioskApp(root)
    root.mainloop()
