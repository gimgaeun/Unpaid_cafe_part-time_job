import tkinter as tk
from tkinter import messagebox, ttk

from models import Product
from product_manager import VALID_TEMP_TYPES

TEMP_TYPE_LABELS = {
    "BOTH": "BOTH (HOT/ICE 둘 다)",
    "HOT": "HOT (HOT 전용)",
    "ICE": "ICE (ICE 전용)",
    "NONE": "NONE (온도 없음)",
}


class PosMenuUI:
    def __init__(
        self,
        parent,
        product_manager,
        signal_manager,
        products_file,
        image_loader,
        get_categories_fn,
        render_categories_fn,
        get_temp_type_fn,
        on_back,
    ):
        self.frame = tk.Frame(parent, bg="#f5f6f8")
        self.product_manager = product_manager
        self.signal_manager = signal_manager
        self.products_file = products_file
        self.image_loader = image_loader
        self.get_categories = get_categories_fn
        self.render_categories = render_categories_fn
        self.get_temp_type = get_temp_type_fn
        self.on_back = on_back

        self.selected_product = None
        self.selected_category = "전체"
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
            text="포스기 – 메뉴 관리",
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

        content = tk.Frame(self.frame, bg="#f5f6f8")
        content.pack(fill=tk.BOTH, expand=True, padx=16, pady=(0, 14))
        content.grid_rowconfigure(0, weight=1)
        content.grid_columnconfigure(0, weight=3)
        content.grid_columnconfigure(1, weight=2)

        left_card = tk.Frame(
            content,
            bg="#ffffff",
            highlightbackground="#d9dfe6",
            highlightthickness=1,
            padx=14,
            pady=14,
        )
        left_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        tk.Label(
            left_card,
            text="등록된 상품 목록",
            font=("맑은 고딕", 13, "bold"),
            bg="#ffffff",
            fg="#111827",
            anchor="w",
        ).pack(fill=tk.X, pady=(0, 6))

        self.category_bar = tk.Frame(left_card, bg="#ffffff")
        self.category_bar.pack(fill=tk.X, pady=(0, 8))

        self.list_canvas = tk.Canvas(left_card, bg="#ffffff", highlightthickness=0)
        m_scroll = ttk.Scrollbar(
            left_card, orient=tk.VERTICAL, command=self.list_canvas.yview
        )
        self.list_inner = tk.Frame(self.list_canvas, bg="#ffffff")
        self.list_inner.bind(
            "<Configure>",
            lambda e: self.list_canvas.configure(
                scrollregion=self.list_canvas.bbox("all")
            ),
        )
        m_win = self.list_canvas.create_window(
            (0, 0), window=self.list_inner, anchor="nw"
        )
        self.list_canvas.bind(
            "<Configure>", lambda e: self.list_canvas.itemconfig(m_win, width=e.width)
        )
        self.list_canvas.configure(yscrollcommand=m_scroll.set)
        self.list_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        m_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        right_card = tk.Frame(
            content,
            bg="#ffffff",
            highlightbackground="#d9dfe6",
            highlightthickness=1,
            padx=16,
            pady=14,
        )
        right_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))

        tk.Label(
            right_card,
            text="상품 등록 / 정보 수정",
            font=("맑은 고딕", 13, "bold"),
            bg="#ffffff",
            fg="#111827",
            anchor="w",
        ).pack(fill=tk.X, pady=(0, 10))

        # 입력창 생성
        def make_field(label_text):
            tk.Label(
                right_card,
                text=label_text,
                font=("맑은 고딕", 10, "bold"),
                bg="#ffffff",
                fg="#374151",
                anchor="w",
            ).pack(fill=tk.X, pady=(4, 2))
            var = tk.StringVar()
            ent = tk.Entry(
                right_card,
                textvariable=var,
                font=("맑은 고딕", 11),
                bg="#f9fafb",
                fg="#111827",
                relief=tk.FLAT,
                highlightbackground="#cbd5e1",
                highlightthickness=1,
            )
            ent.pack(fill=tk.X, ipady=4)
            return var

        self.name_var = make_field("상품명 (쉼표 불가)")
        self.price_var = make_field("가격 (원, 0 이상 정수)")
        self.category_var = make_field("카테고리 (예: 커피, 디저트, 에이드)")

        tk.Label(
            right_card,
            text="온도 가능 여부",
            font=("맑은 고딕", 10, "bold"),
            bg="#ffffff",
            fg="#374151",
            anchor="w",
        ).pack(fill=tk.X, pady=(4, 2))

        self.temp_type_var = tk.StringVar(value="BOTH")
        temp_combo = ttk.Combobox(
            right_card,
            textvariable=self.temp_type_var,
            values=["BOTH", "HOT", "ICE", "NONE"],
            state="readonly",
            font=("맑은 고딕", 11),
        )
        temp_combo.pack(fill=tk.X, ipady=2)

        self.temp_desc_label = tk.Label(
            right_card,
            text=TEMP_TYPE_LABELS["BOTH"],
            font=("맑은 고딕", 9),
            bg="#ffffff",
            fg="#6b7280",
            anchor="w",
        )
        self.temp_desc_label.pack(fill=tk.X, pady=(2, 0))
        temp_combo.bind(
            "<<ComboboxSelected>>",
            lambda e: self.temp_desc_label.config(
                text=TEMP_TYPE_LABELS.get(
                    self.temp_type_var.get(), "BOTH (HOT/ICE 둘 다)"
                )
            ),
        )

        self.options_var = make_field("추가 옵션 (형식: 샷 추가:600|시럽 추가:500)")

        self.sold_out_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            right_card,
            text="품절 상태",
            variable=self.sold_out_var,
            font=("맑은 고딕", 11, "bold"),
            bg="#ffffff",
            fg="#dc2626",
            activebackground="#ffffff",
        ).pack(anchor="w", pady=(8, 10))

        btn_grid = tk.Frame(right_card, bg="#ffffff")
        btn_grid.pack(fill=tk.X, pady=(4, 8))
        btn_grid.grid_columnconfigure(0, weight=1)
        btn_grid.grid_columnconfigure(1, weight=1)

        tk.Button(
            btn_grid,
            text="신규 상품 등록",
            font=("맑은 고딕", 11, "bold"),
            bg="#2b7de9",
            fg="#ffffff",
            relief=tk.FLAT,
            pady=6,
            cursor="hand2",
            command=self.add_product,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 4), pady=(0, 6))

        tk.Button(
            btn_grid,
            text="선택 상품 수정 저장",
            font=("맑은 고딕", 11, "bold"),
            bg="#16a34a",
            fg="#ffffff",
            relief=tk.FLAT,
            pady=6,
            cursor="hand2",
            command=self.update_product,
        ).grid(row=0, column=1, sticky="ew", padx=(4, 0), pady=(0, 6))

        tk.Button(
            btn_grid,
            text="선택 상품 삭제",
            font=("맑은 고딕", 11, "bold"),
            bg="#dc2626",
            fg="#ffffff",
            relief=tk.FLAT,
            pady=6,
            cursor="hand2",
            command=self.delete_product,
        ).grid(row=1, column=0, sticky="ew", padx=(0, 4))

        tk.Button(
            btn_grid,
            text="입력 초기화",
            font=("맑은 고딕", 11, "bold"),
            bg="#e5e7eb",
            fg="#111827",
            relief=tk.FLAT,
            pady=6,
            cursor="hand2",
            command=self.clear_form,
        ).grid(row=1, column=1, sticky="ew", padx=(4, 0))

    # 입력창 초기화
    def clear_form(self):
        self.selected_product = None
        self.name_var.set("")
        self.price_var.set("")
        self.category_var.set("")
        self.temp_type_var.set("BOTH")
        self.temp_desc_label.config(text=TEMP_TYPE_LABELS["BOTH"])
        self.options_var.set("")
        self.sold_out_var.set(False)

    # 상품 선택
    def select_product(self, product):
        self.selected_product = product
        self.name_var.set(product.name)
        self.price_var.set(str(product.price))
        self.category_var.set(product.category)
        t_type = self.get_temp_type(product)
        self.temp_type_var.set(t_type)
        self.temp_desc_label.config(text=TEMP_TYPE_LABELS[t_type])
        self.options_var.set(
            "|".join(f"{k}:{v}" for k, v in (product.options or {}).items())
        )
        self.sold_out_var.set(bool(product.sold_out))

    # 카테고리 선택
    def select_category(self, category):
        self.selected_category = category
        self.render()
        if self.list_canvas.winfo_exists():
            self.list_canvas.yview_moveto(0.0)

    # 상품 목록 표시
    def render(self):
        categories = self.get_categories(include_sold_out=True)
        if self.selected_category not in categories:
            self.selected_category = "전체"

        self.render_categories(
            self.category_bar, categories, self.selected_category, self.select_category
        )

        for widget in self.list_inner.winfo_children():
            widget.destroy()

        filtered = sorted(
            self.product_manager.filter_category(self.selected_category),
            key=lambda p: p.price,
        )
        if not filtered:
            tk.Label(
                self.list_inner,
                text="해당 카테고리에 등록된 상품이 없습니다.",
                font=("맑은 고딕", 12),
                bg="#ffffff",
                fg="#6b7280",
            ).pack(pady=30)
            self.list_inner.update_idletasks()
            self.list_canvas.configure(scrollregion=self.list_canvas.bbox("all"))
            self.list_canvas.yview_moveto(0.0)
            return

        for prod in filtered:
            is_sel = (
                self.selected_product is not None
                and self.selected_product.name == prod.name
            )
            row = tk.Frame(
                self.list_inner,
                bg="#eef4fc" if is_sel else "#ffffff",
                highlightbackground="#2b7de9" if is_sel else "#e5e7eb",
                highlightthickness=1,
                padx=10,
                pady=8,
            )
            row.pack(fill=tk.X, pady=(0, 8))

            tk_img = self.image_loader(prod.name, width=84, height=78)
            img_box = tk.Frame(row, bg="#ffffff", width=88, height=82)
            img_box.pack(side=tk.LEFT, padx=(0, 12))
            img_box.pack_propagate(False)
            if tk_img is not None:
                lbl = tk.Label(img_box, image=tk_img, bg="#ffffff")
                lbl.image = tk_img
                lbl.place(relx=0.5, rely=0.5, anchor="center")
            else:
                tk.Label(
                    img_box,
                    text="이미지\n없음",
                    font=("맑은 고딕", 9),
                    bg="#e5e7eb",
                    fg="#6b7280",
                ).place(relx=0.5, rely=0.5, anchor="center")

            info = tk.Frame(row, bg=row["bg"])
            info.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

            status_txt = "품절" if prod.sold_out else "판매중"
            status_fg = "#dc2626" if prod.sold_out else "#16a34a"
            t_type = self.get_temp_type(prod)

            tk.Label(
                info,
                text=f"{prod.name}  ({prod.category})  -  {prod.price:,}원  [{status_txt}]  [{t_type}]",
                font=("맑은 고딕", 11, "bold"),
                bg=row["bg"],
                fg="#111827",
                anchor="w",
            ).pack(fill=tk.X)

            opt_txt = (
                ", ".join(f"{k}(+{v:,}원)" for k, v in prod.options.items())
                if prod.options
                else "없음"
            )
            tk.Label(
                info,
                text=f"옵션: {opt_txt}",
                font=("맑은 고딕", 9),
                bg=row["bg"],
                fg=status_fg if prod.sold_out else "#4b5563",
                anchor="w",
                wraplength=460,
                justify=tk.LEFT,
            ).pack(fill=tk.X, pady=(2, 0))

            tk.Button(
                row,
                text="선택",
                font=("맑은 고딕", 10, "bold"),
                bg="#2b7de9",
                fg="#ffffff",
                relief=tk.FLAT,
                padx=10,
                pady=4,
                cursor="hand2",
                command=lambda p=prod: self.select_product(p),
            ).pack(side=tk.RIGHT)

        self.list_inner.update_idletasks()
        self.list_canvas.configure(scrollregion=self.list_canvas.bbox("all"))
        self.list_canvas.yview_moveto(0.0)

    # 상품 정보 검사
    def parse_inputs(self):
        name = self.name_var.get().strip()
        category = self.category_var.get().strip()
        price_raw = self.price_var.get().replace(",", "").strip()
        val = (self.temp_type_var.get() or "BOTH").strip().upper()
        temp_type = val if val in VALID_TEMP_TYPES else "BOTH"

        if not name:
            messagebox.showwarning("입력 오류", "상품명을 입력해 주세요.")
            return None
        if "," in name:
            messagebox.showwarning(
                "입력 오류", "상품명에 쉼표(,)는 포함할 수 없습니다."
            )
            return None
        if not category:
            messagebox.showwarning("입력 오류", "카테고리를 입력해 주세요.")
            return None
        try:
            price = int(price_raw)
            if price < 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("입력 오류", "가격은 0 이상의 정수로 입력해 주세요.")
            return None

        ok, options, err_msg = self.product_manager.parse_options_strict(
            self.options_var.get()
        )
        if not ok:
            messagebox.showwarning("입력 오류", err_msg)
            return None

        return name, price, category, bool(self.sold_out_var.get()), options, temp_type

    # 저장 후 알림
    def save_and_notify(self):
        try:
            self.product_manager.save_products(self.products_file)
        except OSError:
            messagebox.showerror("저장 오류", "상품 정보 파일 저장에 실패했습니다.")
            return False
        self.signal_manager.update_signal()
        self.render()
        return True

    # 상품 추가
    def add_product(self):
        parsed = self.parse_inputs()
        if parsed is None:
            return
        name, price, category, sold_out, options, temp_type = parsed
        if any(p.name == name for p in self.product_manager.products):
            messagebox.showwarning("중복 상품", f"'{name}' 상품이 이미 존재합니다.")
            return

        new_prod = Product(
            name, price, category, sold_out, options, temp_type=temp_type
        )
        self.product_manager.products.append(new_prod)
        if self.save_and_notify():
            self.select_product(new_prod)
            messagebox.showinfo("등록 완료", f"'{name}' 상품이 추가되었습니다.")

    # 상품 수정
    def update_product(self):
        if self.selected_product is None:
            messagebox.showwarning("선택 필요", "수정할 상품을 먼저 선택해 주세요.")
            return
        parsed = self.parse_inputs()
        if parsed is None:
            return
        name, price, category, sold_out, options, temp_type = parsed
        if name != self.selected_product.name and any(
            p.name == name for p in self.product_manager.products
        ):
            messagebox.showwarning("중복 상품", f"'{name}' 상품명이 이미 존재합니다.")
            return

        self.selected_product.name = name
        self.selected_product.price = price
        self.selected_product.category = category
        self.selected_product.sold_out = sold_out
        self.selected_product.options = options
        self.selected_product.temp_type = temp_type
        if self.save_and_notify():
            messagebox.showinfo("수정 완료", f"'{name}' 상품 정보가 저장되었습니다.")

    # 상품 삭제
    def delete_product(self):
        if self.selected_product is None:
            messagebox.showwarning("선택 필요", "삭제할 상품을 먼저 선택해 주세요.")
            return
        target = self.selected_product
        if not messagebox.askyesno(
            "삭제 확인", f"'{target.name}' 상품을 삭제하시겠습니까?"
        ):
            return
        self.product_manager.products = [
            p for p in self.product_manager.products if p is not target
        ]
        self.clear_form()
        if self.save_and_notify():
            messagebox.showinfo("삭제 완료", f"'{target.name}' 상품이 삭제되었습니다.")
