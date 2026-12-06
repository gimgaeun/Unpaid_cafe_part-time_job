# 옵션 표시 처리

from collections import Counter

TEMP_OPTIONS = {"HOT", "ICE"}


class OptionManager:
    # 온도 옵션과 추가 옵션 분리
    def split_temp_and_options(self, options):
        items = list(options or [])
        temps = [opt for opt in items if opt in TEMP_OPTIONS]
        extra_options = [opt for opt in items if opt not in TEMP_OPTIONS]
        temp_label = temps[0] if temps else "없음"
        return temp_label, extra_options

    # 문자열로 변환
    def format_options_summary(self, options, compact_extra=False):
        temp_label, extra_options = self.split_temp_and_options(options)
        parts = []
        if temp_label != "없음":
            parts.append(temp_label)
        if extra_options:
            counts = Counter(extra_options)
            formatted_extras = []
            for name, cnt in counts.items():
                label = name.replace(" ", "") if compact_extra else name
                formatted_extras.append(f"{label} x{cnt}" if cnt > 1 else label)
            parts.append(", ".join(formatted_extras))
        return ", ".join(parts) if parts else "없음"
