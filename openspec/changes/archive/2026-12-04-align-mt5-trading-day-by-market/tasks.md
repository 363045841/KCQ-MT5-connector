# Tasks

## 1. 实现

- [x] 1.1 `align`：NY-close 锚支持 `D`，抽出 `_ny_session_days` 供日线与 4h 共用
- [x] 1.2 `routes._load_by_aggregation`：非加密 + `europe-traditional` + `D/240` 走 NY-close；加密中立
- [x] 1.3 `aggregator`：实时尾部与 REST 同口径（同分派、同锚）
- [x] 1.4 描述符 `sessionId` 按市场：`MT5-CRYPTO` / `MT5-FX`
- [x] 1.5 报价基准改用同一分派，昨收与日线边界一致

## 2. 验证

- [x] 2.1 `test_align.py`：日线 NY-close 冬/夏令时、周开盘并入当天、W 拒绝 ny_close 锚
- [x] 2.2 `test_routes.py`：日线按 NY-close 聚合、加密日线原生透传、描述符 sessionId 分派
- [x] 2.3 `uv run pytest` 全量通过（80 passed）
- [x] 2.4 `openspec validate --all --strict` 通过
