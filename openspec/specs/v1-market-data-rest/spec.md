# V1 Market Data REST Specification

## Purpose

实现 KCQ-NexusAI 的 market-data V1 REST 协议（probe / instruments/search / bars），
让前端 core 行情层把本连接器当作任意 V1 数据源消费。响应统一 `{data, requestId}` envelope，
错误统一 `{error: {code, message}, requestId}`。契约唯一权威是前端
`packages/core/src/data/provider/protocol/types.ts`；本规格描述连接器侧的实现承诺。

## Requirements

### Requirement: 探测端点如实上报连接与对齐状态

系统 SHALL 提供 `GET /api/v1/market-data/sources/mt5/probe`，返回
`status`（online/degraded/offline）、`checkedAt`、`latencyMs`，以及
`alignment`（enabled/anchor/serverOffsetMinutes/offsetMeasured）和 `capabilities`
（instrumentTypes + bars periods/adjustments + liveBars 实时 K 线能力）。探测失败 SHALL 返回 200 + offline，
而非 5xx——前端依赖 probe 判定可达性。

#### Scenario: 终端在线

- **WHEN** MT5 终端已连接
- **THEN** 响应 `data.status` 为 `online`，`alignment.enabled` 按 `ALIGN_UTC` 开关给出、`alignment.anchor` 为 `UTC` 或 `off`
- **THEN** `capabilities.bars.periods` 覆盖 1min/5min/15min/30min/60min/4h/daily/weekly/monthly
- **THEN** `capabilities.liveBars` 为 true，声明 `/stream` 实时 K 线流对所有已声明周期可用

#### Scenario: 终端离线

- **WHEN** 终端未连接或网关未初始化
- **THEN** 响应 `data.status` 为 `offline`，`alignment.enabled` 为 false，HTTP 状态码仍为 200

### Requirement: 品种目录搜索遵循协议校验

系统 SHALL 提供 `POST /api/v1/market-data/instruments/search`：sourceId 必须为 `mt5`，
instrumentTypes 必须是协议枚举子集（否则 400 INVALID_REQUEST）；命中项映射为
InstrumentDescriptor（id=`mt5:<SYMBOL>`、providerRef=`{symbol}`、tickSize/lotSize 来自
终端元数据）。`sessionId` SHALL 按市场模型声明为 `MT5-CRYPTO`（加密，UTC 自然日）或
`MT5-FX`（其余，纽约 17:00 收盘日界）。终端不可用时 SHALL 返回 502 UPSTREAM_UNAVAILABLE。

#### Scenario: 关键字命中

- **WHEN** 关键字匹配品种代码或描述（大小写不敏感）
- **THEN** 返回去重后的描述符列表，instrumentType 由命名启发式判定（无法判定为 unknown）

#### Scenario: 非法 instrumentTypes

- **WHEN** 请求携带协议枚举之外的 instrumentType（如 `commodity`）
- **THEN** 返回 400，error.code 为 `INVALID_REQUEST`

### Requirement: K 线端点游标分页与能力校验

系统 SHALL 提供 `POST /api/v1/market-data/bars`：period/adjustment 不支持时返回
400 `UNSUPPORTED_CAPABILITY`。`beforeTimestamp`（UTC 毫秒，排他上界）为空时返回
最新一页；非空时经服务器时间轴反向换算取窗口（含 ≥48h 前置余量）。`olderData`
SHALL 按终端事实判定：满页为 `available`；不满页时在取数窗口左侧先探 72 小时、
再探 14 天，任一段非空为 `available`，两段皆空为 `exhausted`；探路窗口 SHALL
跨过休市，SHALL NOT 因周末/节假日缺口误判见底。无游标的首屏不做探测，直接给
`exhausted`，由 `truncated` 表达窗口未覆盖。`timezone` 恒为 `UTC`。

#### Scenario: 最新一页

- **WHEN** 请求不含 beforeTimestamp
- **THEN** 返回升序、末位为最新一根的序列，条数 ≤ limit

#### Scenario: 向前翻页

- **WHEN** 请求携带 beforeTimestamp
- **THEN** 返回时间戳严格小于该值的最后 limit 根

#### Scenario: 周末缺口不误判见底

- **WHEN** beforeTimestamp 翻页因周末闭市只返回约 730 根（limit 1000），
  且终端在取数窗口左侧仍有 bar
- **THEN** olderData 为 available，下游可继续向前翻页

#### Scenario: 小周期不满页仍可继续

- **WHEN** 1 分钟周期翻页因周末缺口只返回数百根（limit 1000），
  且终端在取数窗口左侧仍有 bar
- **THEN** olderData 为 available，不因 48h 余量占名义跨度过大而误判见底

#### Scenario: 游标落在周末不误判见底

- **WHEN** beforeTimestamp 为周日 21:00（UTC），H1 翻页返回 720 根（limit 1000），
  取数窗口左端落在周六、其前 2 小时全在休市（周末闭市约 49 小时）
- **THEN** 72 小时探路窗口跨过休市命中更早的 bar，olderData 为 available

#### Scenario: 终端历史到底时判耗尽

- **WHEN** beforeTimestamp 翻页不满页，且终端在取数窗口左侧 72 小时与 14 天两段
  探路窗口内都没有 bar
- **THEN** olderData 为 exhausted

#### Scenario: 不支持的能力

- **WHEN** period 为 `quarterly` 或 adjustment 为 `qfq`
- **THEN** 返回 400 UNSUPPORTED_CAPABILITY

### Requirement: 交易日历端点提供未来槽位时间戳

系统 SHALL 提供 `POST /api/v1/market-data/trading-calendar`：以 `anchorTimestamp`
（末根 UTC 毫秒）为起点、按 `period` 步长外推至多 `count` 个未来槽位时间戳，
响应 `{anchorTimestamp, futureTimestamps}` 且 `futureTimestamps` 恒 ≤ count
（引擎对超长响应整包丢弃）。crypto 品种 24/7 线性外推；传统资产跳周六/周日
（UTC 判定，周五收/周一开的精确时刻不建模——轴显示粒度足够，且与下游
"周日短棒不入状态机"口径一致）。period 不支持时返回 400；sourceId 不匹配
返回 400 INVALID_REQUEST。源级 capabilities 与品种级 capabilities 均 SHALL
声明 `tradingCalendar: true`（引擎三重 capability 门）。

#### Scenario: crypto 线性外推

- **WHEN** BTCUSD 自周五 12:00 UTC 请求 48 个槽位
- **THEN** 返回 48 个连续小时槽（含周六，无缺口）

#### Scenario: 传统资产跳周末

- **WHEN** XAUUSD 自周五 12:00 UTC 请求跨周末的 120 个槽位
- **THEN** 任一槽位都不落在周六/周日（UTC weekday 5/6）

#### Scenario: 能力声明

- **WHEN** probe 或 instruments/search
- **THEN** capabilities.tradingCalendar 为 true

### Requirement: K 线请求显式声明聚合模式

`barAggregation` SHALL 可选，取值只能为 `original`、`aligned` 或
`europe-traditional`；缺失时按终端品牌解析缺省口径，非法值由请求体校验拒绝（HTTP 422）。
响应 SHALL 回显实际生效口径；probe SHALL 上报 `defaultBarAggregation` 与
`capabilities.bars.barAggregations`。

`original` SHALL 读原生周期并把伪 UTC 转真 UTC，不做重采样。`aligned` SHALL 在
`ALIGN_UTC=on` 时按 UTC 自然边界重采样，关闭时返回 400 `UNSUPPORTED_CAPABILITY`。
`europe-traditional` SHALL 对非加密的 `4h`/`D` 自 H1 按纽约 17:00 日界聚合（边界见
`exness-alignment`），加密原生透传，其余周期等同 `original`。

#### Scenario: 非法聚合模式被拒绝

- **WHEN** 请求 `barAggregation=weekly-close`
- **THEN** 请求体校验失败，HTTP 状态码 422，序列不返回

#### Scenario: Exness 终端缺省修正口径

- **WHEN** 请求 `period=D` 且未携带 `barAggregation`，终端为 Exness
- **THEN** 响应回显 `barAggregation=europe-traditional`，日线按纽约 17:00 日界切分

#### Scenario: 非 Exness 终端缺省原生口径

- **WHEN** 请求未携带 `barAggregation`，终端非 Exness
- **THEN** 响应回显 `barAggregation=original`，序列原样透传

#### Scenario: 显式传值覆盖缺省

- **WHEN** Exness 终端请求携带 `barAggregation=original`
- **THEN** 返回未修正的原生序列

#### Scenario: 原生周期仍校正 UTC

- **WHEN** 请求 `period=D` 且 `barAggregation=original`
- **THEN** 系统从 MT5 D1 周期读取数据
- **THEN** 响应时间戳为服务器伪 UTC 经偏移校正后的真 UTC

#### Scenario: 对齐周期重采样

- **WHEN** 请求 `period=D`、`barAggregation=aligned` 且 `ALIGN_UTC=on`
- **THEN** 系统从 MT5 H1 周期读取并按 UTC 自然边界重采样

#### Scenario: 对齐模式不可用

- **WHEN** 请求 `barAggregation=aligned` 且 `ALIGN_UTC=off`
- **THEN** 系统返回 400 `UNSUPPORTED_CAPABILITY`

#### Scenario: 非加密 4h 与日线走 NY-close

- **WHEN** 请求 XAUUSD `period=240` 或 `D` 且 `barAggregation=europe-traditional`
- **THEN** 系统自 H1 按纽约 17:00 日界聚合，日线时间戳等于该交易日首根 H1 时刻

#### Scenario: 加密品种不套锚

- **WHEN** 请求 BTCUSD `period=D` 且 `barAggregation=europe-traditional`
- **THEN** 原生日线透传（时间戳为 UTC 零点），不套用 NY-close 日界

#### Scenario: 低周期等同原生

- **WHEN** 请求 `period=15` 且 `barAggregation=europe-traditional`
- **THEN** 序列与 `original` 一致，仅做真 UTC 转换

#### Scenario: probe 上报缺省口径

- **WHEN** 请求 probe
- **THEN** 根部 `defaultBarAggregation` 与 `capabilities.bars.barAggregations` 均按上述规则给出
