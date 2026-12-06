# 포스기 매출 분석 화면

from datetime import datetime
import tkinter as tk
from tkinter import messagebox, ttk


class PosSalesUI:
    def __init__(
        self,
        parent,
        root,
        sales_manager,
        order_manager,
        product_manager,
        sales_file,
        products_file,
        on_back,
    ):
        self.frame = tk.Frame(parent, bg="#f5f6f8")
        self.root = root
        self.sales_manager = sales_manager
        self.order_manager = order_manager
        self.product_manager = product_manager
        self.sales_file = sales_file
        self.products_file = products_file
        self.on_back = on_back

        self.view_mode = "chart"
        self.last_chart_payload = None
        self.build_ui()

    # 화면 생성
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
            text="포스기 – 매출 분석",
            font=("맑은 고딕", 17, "bold"),
            bg="#ffffff",
            fg="#111827",
        ).pack(side=tk.LEFT)

        right_top_grp = tk.Frame(top_bar, bg="#ffffff")
        right_top_grp.pack(side=tk.RIGHT)

        self.toggle_btn = tk.Button(
            right_top_grp,
            text="상세보기",
            font=("맑은 고딕", 11, "bold"),
            bg="#eef4fc",
            fg="#2b7de9",
            activebackground="#dbeafe",
            activeforeground="#1d63c2",
            relief=tk.FLAT,
            padx=14,
            pady=6,
            cursor="hand2",
            command=self.toggle_view_mode,
        )
        self.toggle_btn.pack(side=tk.LEFT, padx=(0, 8))

        tk.Button(
            right_top_grp,
            text="메인 화면으로",
            font=("맑은 고딕", 11, "bold"),
            bg="#e5e7eb",
            fg="#111827",
            relief=tk.FLAT,
            padx=14,
            pady=6,
            cursor="hand2",
            command=self.on_back,
        ).pack(side=tk.LEFT)

        filter_bar = tk.Frame(
            self.frame,
            bg="#ffffff",
            highlightbackground="#d9dfe6",
            highlightthickness=1,
            padx=16,
            pady=12,
        )
        filter_bar.pack(fill=tk.X, padx=16, pady=(0, 10))

        tk.Label(
            filter_bar,
            text="조회 조건:",
            font=("맑은 고딕", 11, "bold"),
            bg="#ffffff",
            fg="#111827",
        ).pack(side=tk.LEFT)

        self.mode_var = tk.StringVar(value="전체 매출")
        mode_combo = ttk.Combobox(
            filter_bar,
            textvariable=self.mode_var,
            values=["전체 매출", "기간별", "상품별", "카테고리별"],
            state="readonly",
            width=14,
            font=("맑은 고딕", 11),
        )
        mode_combo.pack(side=tk.LEFT, padx=(6, 16))
        mode_combo.bind("<<ComboboxSelected>>", lambda e: self.render())

        today_str = datetime.now().strftime("%Y-%m-%d")
        tk.Label(
            filter_bar,
            text="시작일 (YYYY-MM-DD):",
            font=("맑은 고딕", 10),
            bg="#ffffff",
            fg="#374151",
        ).pack(side=tk.LEFT)
        self.start_date_var = tk.StringVar(value=today_str)
        tk.Entry(
            filter_bar,
            textvariable=self.start_date_var,
            width=12,
            font=("맑은 고딕", 10),
        ).pack(side=tk.LEFT, padx=(4, 10))

        tk.Label(
            filter_bar,
            text="종료일 (YYYY-MM-DD):",
            font=("맑은 고딕", 10),
            bg="#ffffff",
            fg="#374151",
        ).pack(side=tk.LEFT)
        self.end_date_var = tk.StringVar(value=today_str)
        tk.Entry(
            filter_bar,
            textvariable=self.end_date_var,
            width=12,
            font=("맑은 고딕", 10),
        ).pack(side=tk.LEFT, padx=(4, 12))

        tk.Button(
            filter_bar,
            text="조회",
            font=("맑은 고딕", 11, "bold"),
            bg="#0f766e",
            fg="#ffffff",
            relief=tk.FLAT,
            padx=14,
            pady=4,
            cursor="hand2",
            command=self.render,
        ).pack(side=tk.LEFT)

        result_card = tk.Frame(
            self.frame,
            bg="#ffffff",
            highlightbackground="#d9dfe6",
            highlightthickness=1,
            padx=18,
            pady=14,
        )
        result_card.pack(fill=tk.BOTH, expand=True, padx=16, pady=(0, 14))

        self.chart_wrap = tk.Frame(result_card, bg="#ffffff")
        self.chart_wrap.pack(fill=tk.BOTH, expand=True)

        self.chart_canvas = tk.Canvas(
            self.chart_wrap, bg="#f9fafb", highlightthickness=0
        )
        self.chart_canvas.pack(fill=tk.BOTH, expand=True)
        self.chart_canvas.bind("<Configure>", lambda e: self.redraw_cached_chart())

        self.detail_wrap = tk.Frame(result_card, bg="#ffffff")
        self.sales_text = tk.Text(
            self.detail_wrap,
            font=("맑은 고딕", 11),
            bg="#f9fafb",
            fg="#111827",
            relief=tk.FLAT,
            padx=14,
            pady=14,
            wrap=tk.WORD,
        )
        s_scroll = ttk.Scrollbar(
            self.detail_wrap, orient=tk.VERTICAL, command=self.sales_text.yview
        )
        self.sales_text.configure(yscrollcommand=s_scroll.set)
        self.sales_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        s_scroll.pack(side=tk.RIGHT, fill=tk.Y)

    # 차트 / 상세보기 모드 변경
    def toggle_view_mode(self):
        if self.view_mode == "chart":
            self.view_mode = "detail"
            self.toggle_btn.config(text="그래프 보기")
            self.chart_wrap.pack_forget()
            self.detail_wrap.pack(fill=tk.BOTH, expand=True)
        else:
            self.view_mode = "chart"
            self.toggle_btn.config(text="상세보기")
            self.detail_wrap.pack_forget()
            self.chart_wrap.pack(fill=tk.BOTH, expand=True)
            self.redraw_cached_chart()

    # 상세 매출 결과 표시
    def set_output(self, text):
        self.sales_text.configure(state=tk.NORMAL)
        self.sales_text.delete("1.0", tk.END)
        self.sales_text.insert(tk.END, text)
        self.sales_text.configure(state=tk.DISABLED)

    # 날짜 입력값 확인
    def parse_period_dates(self):
        s_str = self.start_date_var.get().strip()
        e_str = self.end_date_var.get().strip()
        try:
            start_d = datetime.strptime(s_str, "%Y-%m-%d").date()
            end_d = datetime.strptime(e_str, "%Y-%m-%d").date()
            if start_d > end_d:
                messagebox.showwarning(
                    "기간 오류", "시작 날짜가 종료 날짜보다 늦을 수 없습니다."
                )
                return None
            return s_str, e_str, start_d, end_d
        except ValueError:
            messagebox.showwarning(
                "날짜 형식 오류", "날짜는 YYYY-MM-DD 형식으로 입력해 주세요."
            )
            return None

    # 그래프 데이터 다시 그리기
    def redraw_cached_chart(self):
        if self.last_chart_payload is not None:
            title, subtitle, bars = self.last_chart_payload
            self.draw_bar_chart(title, subtitle, bars)

    # 막대 그래프
    def draw_bar_chart(self, title, subtitle, bars):
        canvas = self.chart_canvas
        canvas.delete("all")
        self.root.update_idletasks()

        w = max(480, canvas.winfo_width())
        h = max(320, canvas.winfo_height())
        pad_left, pad_right = 76, 36
        pad_top, pad_bottom = 78, 72
        plot_w = max(120, w - pad_left - pad_right)
        plot_h = max(100, h - pad_top - pad_bottom)
        base_y = pad_top + plot_h

        canvas.create_text(
            pad_left,
            24,
            text=title,
            font=("맑은 고딕", 14, "bold"),
            fill="#111827",
            anchor="w",
        )
        canvas.create_text(
            pad_left,
            48,
            text=subtitle,
            font=("맑은 고딕", 10),
            fill="#6b7280",
            anchor="w",
        )
        canvas.create_line(pad_left, pad_top, pad_left, base_y, fill="#cbd5e1", width=2)
        canvas.create_line(
            pad_left, base_y, pad_left + plot_w, base_y, fill="#94a3b8", width=2
        )

        if not bars:
            canvas.create_text(
                pad_left + plot_w // 2,
                pad_top + plot_h // 2,
                text="표시할 매출 데이터가 없습니다.",
                font=("맑은 고딕", 12),
                fill="#6b7280",
            )
            return

        max_val = max(max(1, val) for _, val, _ in bars)
        for ratio in (0.0, 0.5, 1.0):
            y_pos = base_y - plot_h * ratio
            if ratio > 0:
                canvas.create_line(
                    pad_left,
                    y_pos,
                    pad_left + plot_w,
                    y_pos,
                    fill="#e5e7eb",
                    dash=(4, 4),
                )
            canvas.create_text(
                pad_left - 10,
                y_pos,
                text=f"{int(max_val * ratio):,}원",
                font=("맑은 고딕", 9),
                fill="#4b5563",
                anchor="e",
            )

        count = len(bars)
        slot_w = plot_w / count
        bar_w = max(24, min(76, slot_w * 0.55))
        palette = ["#2b7de9", "#0f766e", "#2563eb", "#0d9488", "#3b82f6", "#14b8a6"]

        for idx, (label, val, sub_note) in enumerate(bars):
            center_x = pad_left + slot_w * (idx + 0.5)
            bar_h = (val / max_val) * (plot_h - 14) if val > 0 else 2
            x0 = center_x - bar_w / 2
            x1 = center_x + bar_w / 2
            y0 = base_y - bar_h
            canvas.create_rectangle(
                x0, y0, x1, base_y, fill=palette[idx % len(palette)], outline=""
            )
            canvas.create_text(
                center_x,
                y0 - 10,
                text=f"{val:,}원",
                font=("맑은 고딕", 10, "bold"),
                fill="#111827",
                anchor="s",
            )
            canvas.create_text(
                center_x,
                base_y + 10,
                text=label,
                font=("맑은 고딕", 10, "bold"),
                fill="#1f2937",
                anchor="n",
            )
            if sub_note:
                canvas.create_text(
                    center_x,
                    base_y + 28,
                    text=sub_note,
                    font=("맑은 고딕", 9),
                    fill="#6b7280",
                    anchor="n",
                )

    # 매출 데이터 화면 표시
    def render(self):
        self.sales_manager.load_sales(self.sales_file)
        mode = self.mode_var.get()

        if mode == "전체 매출":
            total_cnt = len(self.sales_manager.sales)
            total_amt = self.sales_manager.calculate_total_sales()
            lines = [
                "=== 전체 매출 현황 ===",
                f"총 판매 건수: {total_cnt}건",
                f"총 매출액: {total_amt:,}원",
                "",
                "[최근 판매 내역]",
            ]
            if not self.sales_manager.sales:
                lines.append("등록된 매출 내역이 없습니다.")
            else:
                for sale in self.sales_manager.sales:
                    prod_summary = ", ".join(
                        f"{p['name']} x{p['quantity']}" for p in sale.products
                    )
                    lines.append(
                        f"- 주문 #{sale.order_id} ({sale.order_time}) | {prod_summary} | {sale.total_price:,}원"
                    )
            self.set_output("\n".join(lines))

            daily_map = {}
            for sale in self.sales_manager.sales:
                d_str = self.order_manager.extract_date_str(sale.order_time)
                if d_str not in daily_map:
                    daily_map[d_str] = {"cnt": 0, "amt": 0}
                daily_map[d_str]["cnt"] += 1
                daily_map[d_str]["amt"] += sale.total_price

            bars = [
                (d_key, info["amt"], f"{info['cnt']}건")
                for d_key, info in sorted(daily_map.items())
            ]
            self.last_chart_payload = (
                "전체 매출 그래프 (일자별)",
                f"총 판매 {total_cnt}건 · 총 매출 {total_amt:,}원",
                bars,
            )
            self.redraw_cached_chart()
            return

        period = self.parse_period_dates()
        if period is None:
            return
        s_str, e_str, start_d, end_d = period
        filtered = self.sales_manager.filter_date_sales(start_d, end_d)

        if mode == "기간별":
            p_total = sum(s.total_price for s in filtered)
            lines = [
                f"=== 기간별 매출 ({s_str} ~ {e_str}) ===",
                f"주문 건수: {len(filtered)}건",
                f"기간 총 매출: {p_total:,}원",
            ]
            if not filtered:
                lines.append("해당 기간의 매출 내역이 없습니다.")
            self.set_output("\n".join(lines))
            self.last_chart_payload = (
                "기간별 매출 그래프",
                f"조회 기간 {s_str} ~ {e_str} · 총 {p_total:,}원",
                [(f"{s_str} ~ {e_str}", p_total, f"{len(filtered)}건")],
            )
            self.redraw_cached_chart()
            return

        if mode == "상품별":
            stats = self.sales_manager.summarize_items(filtered, lambda p: p["name"])
            heading = f"=== 상품별 매출 ({s_str} ~ {e_str}) ==="
            empty_msg = "해당 기간의 상품별 매출이 없습니다."
            sum_label = "상품별 매출 합계"
            chart_title = "상품별 매출 그래프"
        else:
            self.product_manager.load_products(self.products_file)
            cat_map = {p.name: p.category for p in self.product_manager.products}
            stats = self.sales_manager.summarize_items(
                filtered, lambda p: cat_map.get(p["name"], "미분류")
            )
            heading = f"=== 카테고리별 매출 ({s_str} ~ {e_str}) ==="
            empty_msg = "해당 기간의 카테고리별 매출이 없습니다."
            sum_label = "카테고리별 매출 합계"
            chart_title = "카테고리별 매출 그래프"

        lines = [heading]
        sum_amt = 0
        if not stats:
            lines.append(empty_msg)
        else:
            for key, st in sorted(stats.items()):
                lines.append(f"- {key}: {st['qty']}개 / {st['amt']:,}원")
                sum_amt += st["amt"]
            lines.append(f"\n{sum_label}: {sum_amt:,}원")

        self.set_output("\n".join(lines))
        bars = [(key, st["amt"], f"{st['qty']}개") for key, st in sorted(stats.items())]
        self.last_chart_payload = (
            chart_title,
            f"조회 기간 {s_str} ~ {e_str} · 합계 {sum_amt:,}원",
            bars,
        )
        self.redraw_cached_chart()
