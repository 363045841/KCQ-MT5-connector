# Tasks

## 1. 实现

- [x] 1.1 `align._ny_close_bin_starts_4h` 的日归属与锚改在朴素纽约墙钟域计算
- [x] 1.2 槽序保持绝对时间域 4 小时累加，转换回 UTC

## 2. 验证

- [x] 2.1 `test_align.py` 新增夏令时结束槽位等距用例（2026-11-01 → 22:00/02:00/06:00/10:00）
- [x] 2.2 `test_align.py` 新增夏令时开始单过渡桶用例（2026-03-08 → 14:00/18:00/21:00/01:00）
- [x] 2.3 `uv run pytest` 全量通过
- [x] 2.4 `openspec validate --all --strict` 通过
