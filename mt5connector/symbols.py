# 品种目录工具：品种类型启发式与关键字搜索（纯函数，pytest 直接覆盖）。

from __future__ import annotations

from .gateway import SymbolMeta

# 协议 InstrumentType 枚举（market-data-v1）
INSTRUMENT_TYPES = ("stock", "index", "fund", "etf", "future", "option", "forex", "crypto", "unknown")

# 数据源身份；品种 ID 与选择器、实时订阅、帧载荷共用同一前缀
SOURCE_ID = "mt5"

# 品种 ID 的稳定前缀；MT5 品种名大小写敏感，解析时不做归一
_ID_PREFIX = f"{SOURCE_ID}:"


def instrument_id(symbol: str) -> str:
    """把终端品种名转换为协议里的稳定品种 ID。"""
    return f"{_ID_PREFIX}{symbol}"


def symbol_from_instrument_id(value: str) -> str | None:
    """从协议品种 ID 还原终端品种名；前缀不匹配时返回 None。"""
    if not value.startswith(_ID_PREFIX):
        return None
    symbol = value[len(_ID_PREFIX):].strip()
    return symbol or None

# 常见指数 CFD 前缀（Exness 命名惯例，尽力而为非精确）
_INDEX_PREFIXES = (
    "US500", "NAS100", "US30", "US100", "USTEC", "GER40", "UK100", "JP225", "HK50", "AUS200",
)

# 常见加密前缀
_CRYPTO_PREFIXES = ("BTC", "ETH", "LTC", "XRP", "SOL", "DOGE", "ADA", "BNB", "DOT", "AVAX")

# 贵金属现货
_METALS_PREFIXES = ("XAU", "XAG", "XPT", "XPD")

# 主要法币后缀（外汇判定）
_FIAT_SUFFIXES = ("USD", "JPY", "EUR", "GBP", "CHF", "AUD", "NZD", "CAD")


# 市场模型标识：KCQ 按它选择交易日边界。外汇/金属/指数在纽约 17:00 收盘，
# 交易日从那里切分；加密 24/7 按 UTC 自然日。两个 id 与 KCQ 的会话配置一一对应。
SESSION_FX = "MT5-FX"
SESSION_CRYPTO = "MT5-CRYPTO"


def session_id_for(symbol: str) -> str:
    """品种所属的市场模型标识（KCQ 会话键）。

    加密 24/7 的周日是完整交易日，按 UTC 自然日；其余品种（外汇、金属、指数、股票等）
    跟随经纪商的纽约 17:00 收盘日界，周开盘后的 2 小时属于当天完整的交易日。

    @param symbol 品种代码
    @returns 会话标识 MT5-CRYPTO / MT5-FX
    """
    return SESSION_CRYPTO if guess_instrument_type(symbol) == "crypto" else SESSION_FX


def guess_instrument_type(symbol: str) -> str:
    """按 symbol 命名启发式判定品种类型；映射到协议枚举，无法判定时 unknown。"""
    s = (symbol or "").upper()
    if s.startswith(_CRYPTO_PREFIXES):
        return "crypto"
    if s.startswith(_INDEX_PREFIXES):
        return "index"
    if s.startswith(_METALS_PREFIXES):
        return "forex"  # 现货贵金属与外汇同为 spot 报价
    if len(s) >= 6 and s.endswith(_FIAT_SUFFIXES):
        return "forex"
    return "unknown"


def search_symbols(
    catalog: list[SymbolMeta], keyword: str, limit: int, instrument_types: list[str] | None = None
) -> list[SymbolMeta]:
    """关键字过滤品种目录：代码或描述子串匹配（大小写不敏感），按代码序返回前 limit 条。"""
    needle = (keyword or "").strip().lower()
    allowed = {cls.lower() for cls in instrument_types} if instrument_types else None
    matched: list[SymbolMeta] = []
    for meta in catalog:
        if needle and needle not in meta.name.lower() and needle not in meta.description.lower():
            continue
        if allowed is not None and guess_instrument_type(meta.name) not in allowed:
            continue
        matched.append(meta)
        if len(matched) >= limit:
            break
    return matched
