# 무급 카페 알바 (Kiosk & POS 시스템)

키오스크(고객 주문 단말기)와 포스기(매장 관리·결제 단말기)를 독립된 프로그램으로 구성하고, CSV 파일 및 신호 파일(`signal.txt`)을 통해 실시간으로 데이터를 동기화하는 카페 주문·관리 시스템입니다.

- **팀명:** 카페 종업원
- **작품명:** 무급 카페 알바
- **개발 기간:** 2026년 11월 3일 ～ 2026년 12월 07일

---

## 1. 프로젝트 개요 및 목표

무인 주문 단말기(키오스크)와 판매자 관리 단말기(포스기)가 역할을 나누어 협력하는 매장 거래 시스템을 설계하고 구현했습니다.

1. 고객이 **키오스크**에서 카테고리별 메뉴를 확인하고 온도·옵션·수량을 선택해 주문 및 결제합니다.
2. 결제 완료 시 주문 내역이 저장되고 신호 값이 갱신되어 **포스기** 화면에 대기 주문이 반영됩니다.
3. 판매자는 **포스기**에서 주문을 확인하고 준비 완료 처리, 메뉴 관리, 매출 분석, 직접 결제를 수행합니다.

---

## 2. 주요 기능

### 키오스크
- **카테고리 및 상품 목록 표시:** 카테고리별 필터링, 가격순 정렬, 상품 이미지(`data/images/상품명.png`) 자동 로딩 및 미존재 시 대체 영역 표시, 품절 상태 반영
- **옵션 및 수량 선택:** 상품 온도 설정(`BOTH`, `HOT`, `ICE`, `NONE`) 및 추가 옵션 선택, 추가 금액 반영, 주문 수량 제한 검사
- **장바구니 관리:** 담은 상품·옵션·수량 표시, 수량 조절(`-`, `+`), 항목 삭제, 총 결제 금액 실시간 계산
- **결제 및 출력:** 카드 결제 및 현금 결제(투입 금액 확인 및 거스름돈 계산), 주문 저장 재시도, 주문표 및 영수증 출력/텍스트 저장
- **실시간 메뉴 동기화:** 백그라운드 신호 감지를 통한 상품 목록 갱신.

### 포스기 (POS)
- **대기 주문 현황 및 완료 처리:** 대기 주문 건수와 주문 내역 확인, 주문 완료 시 매출 기록 반영 및 대기 목록 제거
- **메뉴 관리:** 신규 상품 등록, 기존 상품 정보 수정, 상품 삭제, 품절/온도/옵션 설정 저장 및 신호 갱신을 통한 키오스크 연동
- **매출 분석:** 전체 매출, 기간별 매출, 상품별 매출, 카테고리별 매출 조회(그래프 보기 및 상세보기 지원)
- **직접 결제:** 포스기에서 직접 상품을 담아 옵션 선택 후 현금/카드 결제 및 대기 주문 등록

---

## 3. 데이터 파일 구조

키오스크와 포스기는 별도 프로세스로 실행되며 아래 파일들을 통해 상태를 공유합니다.

| 파일명 | 저장 내용 | 역할 |
| :--- | :--- | :--- |
| `data/products.csv` | 상품명, 가격, 카테고리, 품절 여부, 온도 설정, 옵션 | 포스기가 저장하고 키오스크·포스기가 읽음 |
| `data/orders.csv` | 대기 중인 주문 정보 | 키오스크·직접 결제가 추가하고 포스기가 읽고 완료 시 제거 |
| `data/sales.csv` | 완료된 주문의 매출 기록 | 포스기가 주문 완료 시 추가하고 매출 분석에서 조회 |
| `data/signal.txt` | 변경 알림용 정수 신호 값 | 키오스크·포스기가 신호 감지 및 갱신에 활용 |
| `data/receipts/` | 주문표 및 영수증 `.txt` 출력 파일 | 결제 완료 후 주문표·영수증 텍스트 파일 저장 |
| `data/images/` | 상품 이미지(`.png`) | 상품명과 일치하는 이미지 파일 자동 연결 |

---

## 4. 실행 방법

터미널을 두 개 열어 키오스크와 포스기를 각각 실행합니다.

```bash
# 키오스크 실행
python kiosk_app.py

# 포스기 실행
python pos_app.py
```
---

## 5. 실행 화면

###키오스크
**메인 화면**
<img width="2480" height="1484" alt="image" src="https://github.com/user-attachments/assets/c94b36ca-e854-4f28-a212-d67b91b51296" />

**결제 화면**
<img width="2490" height="1482" alt="image" src="https://github.com/user-attachments/assets/d9235b52-3728-495b-a509-cbfd7c57895c" />

**현금 결제**
<img width="868" height="974" alt="image" src="https://github.com/user-attachments/assets/864225ce-f6e9-43d5-ad62-864fe964068b" />

**주문표**
<img width="630" height="780" alt="image" src="https://github.com/user-attachments/assets/f5dab310-8052-4a2a-b360-48120eb30591" />

**영수증**
<img width="636" height="1084" alt="image" src="https://github.com/user-attachments/assets/57339e7c-8094-4056-af74-b37018dcb3ce" />

###키오스크
**메인 화면**
<img width="2558" height="1552" alt="image" src="https://github.com/user-attachments/assets/445b9f27-88fb-42f5-8019-60128df5488e" />

**메뉴 관리**
<img width="2544" height="1550" alt="image" src="https://github.com/user-attachments/assets/cd19830a-ba0c-4748-a104-c214e24fc4fe" />

**매출 관리**
<img width="2556" height="1556" alt="image" src="https://github.com/user-attachments/assets/cefff990-d8d3-4168-8f2b-cfe6ff31fab6" />

**직접 결제**
<img width="2546" height="1556" alt="image" src="https://github.com/user-attachments/assets/4aba517d-f286-4e0f-b63c-d3e99dd0ee89" />
