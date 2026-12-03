## MODIFIED Requirements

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
