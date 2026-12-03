## ADDED Requirements

### Requirement: europe-traditional 的交易日锚跟随纽约收盘

`europe-traditional` 的日线 SHALL 对非加密品种自 H1 按纽约 17:00 日界聚合
（跟随美国夏令时：冬令时桶起点 = 22:00 UTC、夏令时 = 21:00 UTC）；桶起点即该交易日
首根 H1 所在时刻，周开盘（经纪商周日开盘 2 小时）SHALL NOT 单独占一根日线。
加密品种（24/7，周日为完整交易日）SHALL 保持原生日线透传，不套用该锚。
REST 与 SSE 的同一聚合模式 SHALL 使用同一日界；报价基准查询 SHALL 复用同一分派，
确保昨收与日线序列边界一致。

#### Scenario: 外汇日线按纽约收盘切分

- **WHEN** 请求 XAUUSD `period=D` 且 `barAggregation=europe-traditional`
- **THEN** 每根日线的时间戳 SHALL 等于该交易日的纽约 17:00 对应的真 UTC 时刻
- **THEN** 周开盘至次日纽约收盘之间的 H1 SHALL 聚合进同一根日线

#### Scenario: 加密品种不套锚

- **WHEN** 请求 BTCUSD `period=D` 且 `barAggregation=europe-traditional`
- **THEN** 序列 SHALL 与原生日线一致（时间戳为 UTC 零点，周日 bar 保留）

#### Scenario: 夏令时切换日

- **WHEN** 输入跨越美国夏令时切换日的连续 H1
- **THEN** 桶起点 SHALL 落在真实的纽约 17:00（切换后自动变 1 小时），不出现短桶拼接错误
