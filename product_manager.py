# 상품 관리


import csv
from models import Product

VALID_TEMP_TYPES = {"BOTH", "HOT", "ICE", "NONE"}


class ProductManager:
    def __init__(self):
        self.products = []

    # 온도타입 정상화
    def normalize_temp_type(self, value):
        normalized = (value or "BOTH").strip().upper()
        return normalized if normalized in VALID_TEMP_TYPES else "BOTH"

    # 문자열 -> 딕셔너리
    def parse_options_text(self, options_text):
        options = {}
        if not options_text:
            return options
        for token in str(options_text).split("|"):
            token = token.strip()
            if not token or ":" not in token:
                continue
            name, price_str = token.split(":", 1)
            name = name.strip()
            try:
                options[name] = int(price_str.strip())
            except ValueError:
                continue
        return options

    # 문자열 검사
    def parse_options_strict(self, options_text):
        options = {}
        raw = (options_text or "").strip()
        if not raw:
            return True, options, ""

        for token in raw.split("|"):
            token = token.strip()
            if not token:
                continue
            if ":" not in token:
                return (
                    False,
                    {},
                    f"옵션 형식이 올바르지 않습니다: '{token}' (예: 샷 추가:600)",
                )
            opt_name, opt_price_str = token.split(":", 1)
            opt_name = opt_name.strip()
            try:
                opt_price = int(opt_price_str.strip())
                if not opt_name or opt_price < 0:
                    raise ValueError
            except ValueError:
                return False, {}, f"옵션 금액이 올바르지 않습니다: '{token}'"
            options[opt_name] = opt_price

        return True, options, ""

    # 딕셔너리 -> 문자열
    def format_options_text(self, options):
        if not options:
            return ""
        return "|".join(f"{name}:{price}" for name, price in options.items())

    # 상품 정보 파일 읽기
    def load_products(self, filename):
        self.products = []
        try:
            with open(filename, "r", encoding="utf-8-sig", newline="") as file:
                reader = csv.DictReader(file)
                for row in reader:
                    try:
                        options = self.parse_options_text(row.get("options", ""))
                        temp_type = self.normalize_temp_type(row.get("temp_type"))
                        product = Product(
                            row["name"],
                            int(row["price"]),
                            row["category"],
                            row["sold_out"] == "1",
                            options,
                            temp_type=temp_type,
                        )
                        self.products.append(product)
                    except (KeyError, ValueError):
                        print("상품 데이터 형식이 잘못됨")
                        continue
        except FileNotFoundError:
            print()
            print(f"상품 파일을 찾을 수 없습니다: {filename}")

    # 상품 정보 저장
    def save_products(self, filename):
        with open(filename, "w", encoding="utf-8-sig", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(
                ["name", "price", "category", "sold_out", "temp_type", "options"]
            )
            for product in self.products:
                writer.writerow(
                    [
                        product.name,
                        product.price,
                        product.category,
                        1 if product.sold_out else 0,
                        self.normalize_temp_type(getattr(product, "temp_type", "BOTH")),
                        self.format_options_text(product.options),
                    ]
                )

    # 상품 찾기
    def find_product(self, product_name):
        for product in self.products:
            if product.name == product_name:
                return product
        return None

    # 상품 리스트 정렬 (가격순)
    def sort_products(self, products, descending=False):
        return sorted(products, key=lambda p: p.price, reverse=descending)

    # 카테고리별 필터링
    def filter_category(self, category):
        if category == "전체":
            return list(self.products)
        return [p for p in self.products if p.category == category]
