# 로또 6/45 번호 생성기 (개인용)

1~45 중 서로 다른 번호 6개를 무작위로 생성하는 정적 웹사이트입니다.
번호는 무작위로 생성되며 당첨 확률과 무관합니다. 동행복권과 관련 없는 비공식 사이트입니다.

## 파일
- `index.html` — 사이트 전체 (HTML·CSS·JS)
- `winning.json` — 회차별 당첨번호 (1회~최신)
- `update_winning.py` — winning.json에 새 회차 추가 (Python 3, 표준 라이브러리)

## 당첨번호 갱신
```bash
python3 update_winning.py            # 새 회차 추가
python3 update_winning.py --dry-run  # 저장 없이 확인만
```

## 로컬 실행
```bash
python3 -m http.server 8000   # http://localhost:8000
```
