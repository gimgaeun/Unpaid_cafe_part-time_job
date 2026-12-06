# 결제 관리


class PaymentManager:
    def __init__(self):
        self.payment_method = None
        self.total_price = 0
        self.input_money = 0
        self.change = 0

    # 상품 하나 가격 계산
    def calculate_item_price(self, product, options, quantity):
        option_price = sum(product.options.get(option, 0) for option in (options or []))
        return (product.price + option_price) * quantity

    # 전체 주문 금액 계산
    def calculate_total(self, order_items):
        return sum(
            self.calculate_item_price(
                item["product"], item["options"], item["quantity"]
            )
            for item in order_items
        )

    # 현금 결제
    def process_cash(self, input_money):
        self.payment_method = "cash"
        self.input_money = input_money
        if input_money < self.total_price:
            shortage_money = self.total_price - input_money
            print(f"{shortage_money}원 부족")
            return False
        self.change = self.input_money - self.total_price
        print("현금 결제 완료")
        print(f"거스름돈 : {self.change}원")
        return True

    # 카드 결제
    def process_card(self):
        self.payment_method = "card"
        self.change = 0
        print("카드 결제 완료")
        return True

    # 결제 처리
    def process_payment(self, payment_method, total_price, input_money=None):
        self.total_price = total_price
        if payment_method == "cash":
            if input_money is None:
                print("현금 투입 금액 없음")
                return False
            return self.process_cash(input_money)
        if payment_method == "card":
            return self.process_card()
        print("잘못된 결제 수단")
        return False
