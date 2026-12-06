# 주문표, 영수증 관리

import os
from option_manager import OptionManager


class ReceiptManager:
    def __init__(self, output_dir="data/receipts"):
        self.output_dir = output_dir
        self.option_manager = OptionManager()

    def format_payment_method(self, payment_method):
        if payment_method == "card":
            return "카드 결제"
        if payment_method == "cash":
            return "현금 결제"
        return payment_method or "미지정"

    def ensure_output(self):
        os.makedirs(self.output_dir, exist_ok=True)

    def write_txt(self, filename, content):
        self.ensure_output()
        filepath = os.path.join(self.output_dir, filename)
        with open(filepath, "w", encoding="utf-8-sig") as file:
            file.write(content)
        return filepath

    # 주문표 내용 만들기
    def make_order_slip(self, order):
        lines = [
            "================================",
            "             주문표",
            "================================",
            f"주문번호: {order.order_id}",
            f"주문시간: {order.order_time}",
            "--------------------------------",
        ]
        for item in order.products:
            temp_label, extra_options = self.option_manager.split_temp_and_options(
                item.options
            )
            options_text = ", ".join(extra_options) if extra_options else "없음"
            lines.append(f"{item.product.name} x {item.quantity}")
            lines.append(f"  온도: {temp_label}")
            lines.append(f"  옵션: {options_text}")
        lines.append("================================")
        return "\n".join(lines)

    # 영수증 내용 만들기
    def make_receipt(self, order, payment_method=None, change=None):
        lines = [
            "================================",
            "          카페 영수증",
            "================================",
            f"주문번호: {order.order_id}",
            f"주문시간: {order.order_time}",
            "--------------------------------",
        ]
        for item in order.products:
            product = item.product
            quantity = item.quantity
            temp_label, extra_options = self.option_manager.split_temp_and_options(
                item.options
            )

            lines.append(f"{product.name} x {quantity}")
            lines.append(f"  온도: {temp_label}")

            unit_price = product.price
            if extra_options:
                addon_parts = []
                for opt_name in extra_options:
                    opt_price = product.options.get(opt_name, 0)
                    unit_price += opt_price
                    addon_parts.append(f"{opt_name} (+{opt_price}원)")
                lines.append(f"  옵션: {', '.join(addon_parts)}")
            else:
                lines.append("  옵션: 없음")

            lines.append(f"  금액: {unit_price * quantity}원")

        lines.extend(
            [
                "--------------------------------",
                f"결제수단: {self.format_payment_method(payment_method)}",
            ]
        )
        if payment_method == "cash" and change is not None:
            lines.append(f"거스름돈: {change}원")
        lines.extend(
            [
                "--------------------------------",
                f"총 결제 금액: {order.total_price}원",
                "================================",
                "    이용해 주셔서 감사합니다.     ",
                "================================",
            ]
        )
        return "\n".join(lines)

    # 주문표 txt 저장
    def save_order_slip_txt(self, order):
        return self.write_txt(
            f"order_slip_{order.order_id}.txt", self.make_order_slip(order)
        )

    # 영수증 txt 저장
    def save_receipt_txt(self, order, payment_method=None, change=None):
        content = self.make_receipt(order, payment_method=payment_method, change=change)
        return self.write_txt(f"receipt_{order.order_id}.txt", content)

    # 주문표 출력
    def print_order_slip(self, order):
        print(f"\n{self.make_order_slip(order)}")

    # 영수증 출력
    def print_recipt(self, order, payment_method=None, change=None):
        print(
            f"\n{self.make_receipt(order, payment_method=payment_method, change=change)}"
        )
