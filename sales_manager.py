# 매출 관리


import csv
from datetime import datetime
from models import Order
from order_manager import OrderManager


class SalesManager:
    def __init__(self):
        self.sales = []
        self.order_manager = OrderManager()

    # 매출 기록 파일 불러오기
    def load_sales(self, filename):
        self.sales = []
        try:
            with open(filename, "r", encoding="utf-8-sig", newline="") as file:
                reader = csv.DictReader(file)
                for row in reader:
                    try:
                        parsed_products = self.order_manager.parse_order_products(
                            row["products"]
                        )
                        self.sales.append(
                            Order(
                                int(row["order_id"]),
                                row["order_time"],
                                parsed_products,
                                int(row["total_price"]),
                            )
                        )
                    except (KeyError, ValueError):
                        print("매출 데이터 형식이 잘못됨.")
                        continue
        except FileNotFoundError:
            print(f"\n매출 데이터 파일을 찾을 수 없습니다: {filename}")

    # 전체 매출 계산
    def calculate_total_sales(self):
        return sum(sale.total_price for sale in self.sales)

    # 1건 매출 금액 계산
    def calculate_product_price(self, product):
        quantity = product["quantity"]
        price = product["price"] or 0
        option_price = sum(opt["price"] for opt in product.get("options", []))
        return (price + option_price) * quantity

    # 기간 매출 필터링
    def filter_date_sales(self, start, end):
        filtered = []
        for sale in self.sales:
            order_date = datetime.strptime(sale.order_time, "%Y-%m-%d %H:%M:%S").date()
            if start <= order_date <= end:
                filtered.append(sale)
        return filtered

    # 상품별 통계 계산
    def summarize_items(self, filtered_sales, key_fn):
        stats = {}
        for sale in filtered_sales:
            for prod in sale.products:
                key = key_fn(prod)
                if key is None:
                    continue
                if key not in stats:
                    stats[key] = {"qty": 0, "amt": 0}
                stats[key]["qty"] += prod["quantity"]
                stats[key]["amt"] += self.calculate_product_price(prod)
        return stats
