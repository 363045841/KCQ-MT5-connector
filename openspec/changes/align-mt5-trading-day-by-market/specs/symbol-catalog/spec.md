## MODIFIED Requirements

### Requirement: 关键字搜索契约

搜索 SHALL 对品种代码与描述做大小写不敏感的子串匹配，按代码序返回前 limit 条；
instrumentTypes 过滤参数 SHALL 与启发式结果求交。结果描述符 SHALL 满足：
id=`mt5:<SYMBOL>`、sourceId=`mt5`、providerRef=`{symbol}` 原样回传、
capabilities 声明全部支持周期与 `none` 复权。`sessionId` SHALL 按市场模型声明：
加密品种为 `MT5-CRYPTO`（前端按 UTC 自然日切分交易日），其余品种为 `MT5-FX`
（前端按纽约 17:00 收盘切分交易日）；两个取值与前端注册的会话键一一对应。

#### Scenario: 描述匹配

- **WHEN** 以「gold」搜索（XAUUSD 描述为 Gold vs US Dollar）
- **THEN** 命中 XAUUSD

#### Scenario: providerRef 回传

- **WHEN** 前端 bars 请求带回 providerRef
- **THEN** 连接器按 providerRef.symbol 解析品种，不依赖 id 字符串格式

#### Scenario: 会话按市场声明

- **WHEN** 搜索命中 XAUUSD（外汇）与 BTCUSD（加密）
- **THEN** 前者 sessionId 为 `MT5-FX`，后者为 `MT5-CRYPTO`
