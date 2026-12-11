"""삐빅 운영 상태 요약 → ~/Downloads/삐빅업로드/삐빅_상태.md 갱신 + 터미널 출력.
엑셀(발행일정.xlsx)을 읽어 오늘/예정/미완료를 정리하고, 유튜브 재시도 로그 마지막 줄을 붙인다."""
import pathlib
from datetime import datetime

from openpyxl import load_workbook

B = pathlib.Path.home() / "Downloads/삐빅업로드"
LOG = pathlib.Path(__file__).resolve().parents[1] / "data" / "auto-ytretry.log"


def main():
    ws = load_workbook(B / "발행일정.xlsx")["발행일정"]
    rows = [[c.value for c in r] for r in ws.iter_rows(min_row=2) if r[0].value]
    today = datetime.now().strftime("%Y-%m-%d")
    out = [f"# 삐빅 상태 ({datetime.now():%Y-%m-%d %H:%M} 자동 생성)", ""]
    todo_tt = [r for r in rows if "완료" not in str(r[8])]
    todo_yt = [r for r in rows if not str(r[6]).startswith("예약")]
    def line(r): return f"- {r[0]} {r[1]} [{r[2][0]}] {r[4]}  (유튜브:{r[6]} / 틱톡:{r[8]})"
    def sec(title, items):
        return [title, *([line(r) for r in items] or ["- 없음"]), ""]
    out += sec("## 오늘", [r for r in rows if r[0] == today])
    out += sec("## 틱톡 미완료", todo_tt)
    out += sec("## 유튜브 미업로드/대기", todo_yt)
    out += sec("## 다가올 일정(오늘 이후)", [r for r in rows if r[0] > today])
    if LOG.exists():
        last = LOG.read_text(encoding="utf-8", errors="ignore").strip().splitlines()[-3:]
        out += ["## 유튜브 자동 재시도 로그(마지막)", *[f"- {x}" for x in last], ""]
    out += ["## 메모", "- 운영 규칙·한도·폴더는 삐빅_운영가이드.txt, 특이사항은 발행일정.xlsx 특이사항 시트"]
    txt = "\n".join(out)
    (B / "삐빅_상태.md").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
