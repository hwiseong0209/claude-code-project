# 코인 청산 이벤트 백테스트 (베타)

바이낸스 USDT-M 선물 1분봉 + 5분 미결제약정(OI), 2022-01 ~ 2026-10.
"롱/숏 줄청산"은 거래소 과거 청산 데이터가 무료로 없어서 **가격 급변 + OI 급감**(평소 변동성의 4배/3배)으로 추정.

| 파일 | 내용 |
|---|---|
| `src/load_data.py` | 원본 zip -> parquet |
| `src/common.py` | 5분 피처, 청산 이벤트 탐지, 비용 설정 |
| `src/event_study.py` | 이벤트 직후 5~240분 수익률 (따라가기 vs 반대로) |
| `src/backtest.py` | 1분봉 백테스터 (익절/손절/시간청산, 시장가/지정가, 보수적 체결) |
| `src/grid_search.py` | 14,112개 조합: 2022~2024로 고르고 2025~2026.10으로 검증 |
| `src/dip_strategy.py` | 상승추세 눌림목 매수 (현물 1시간봉 2017~) |
| `src/claims_check.py` | 스레드 글 주장 검증 (ETH vs BTC, 물타기, 15분봉 마감) |
| `src/make_chart.py` | `reports/high_winrate_trap.png` |

비용: 시장가 0.07%/회(수수료 0.05% + 슬리피지 0.02%), 지정가 0.02%/회.

```
python3 src/load_data.py      # data/raw 다운로드 후
python3 src/event_study.py 4 3
python3 src/grid_search.py
python3 src/claims_check.py
```
