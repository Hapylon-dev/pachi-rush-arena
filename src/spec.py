from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List, Tuple
import math

# PRA 0.3.4-dev 基本スペック（数値の由来: 詳細統合仕様書 Ver.4.0）
NORMAL_PROB_DENOM: int = 49          # 通常時大当たり確率 1/49
RUSH_ENTRY_RATE: float = 1.0         # RUSH突入率 100%
RUSH_PROB_DENOM: int = 32            # RUSH大当たり確率 1/32
ST_SPINS: int = 80                   # ST回数 80回転
MAX_RESERVE: int = 8                 # RUSH保留上限 8個
RESERVE_HOLD_INTERVAL_SEC: float = 0.12

# ST継続率: 1 - (31/32)^80 = 92.112539%
ST_CONTINUATION_RATE: float = 1.0 - ((RUSH_PROB_DENOM - 1) / RUSH_PROB_DENOM) ** ST_SPINS
EXPECTED_RUSH_HITS: float = ST_CONTINUATION_RATE / (1.0 - ST_CONTINUATION_RATE)

# 通常時回転数帯別・初当たり出玉テーブル（10段階）
NORMAL_FIRST_HIT_TABLE: List[Tuple[int, int, int]] = [
    (1, 5, 300),
    (6, 11, 600),
    (12, 17, 900),
    (18, 24, 1200),
    (25, 33, 1500),
    (34, 44, 1800),
    (45, 58, 2100),
    (59, 78, 2400),
    (79, 112, 2700),
    (113, 999999, 3000),
]

def normal_first_hit_band_probability(low: int, high: int) -> float:
    """Probability that a geometric 1/N first hit lands in [low, high]."""
    q = 1.0 - 1.0 / NORMAL_PROB_DENOM
    return q ** (low - 1) - q ** high


# 通常リーチ後の魚・星数は、リーチ発生時点の当たり事前確率に対して
# 指定した表示信頼度になるよう、当たり/ハズレ別の出現重みを校正する。
NORMAL_REACH_MISS_PROBABILITIES: Dict[str, float] = {"sakibare": 0.14, "quick": 0.04}
NORMAL_FISH_CUE_SPECS: List[Dict[str, object]] = [
    {"name": "ロイヤル・エンペラー", "alias": "絶対王者のディーラー", "icon": "♠", "stars": "★☆☆☆☆☆", "confidence": 0.05, "tier": "最恐のラスボス"},
    {"name": "ブラック・エース", "alias": "無敗のハイローラー", "icon": "A", "stars": "★★☆☆☆☆", "confidence": 0.10, "tier": "格上・難敵"},
    {"name": "アイアン・シャッフル", "alias": "冷徹なカウントマスター", "icon": "♣", "stars": "★★★☆☆☆", "confidence": 0.25, "tier": "勝負どころ"},
    {"name": "クリムゾン・ジャッジ", "alias": "闇のピットボス", "icon": "♦", "stars": "★★★★☆☆", "confidence": 0.55, "tier": "チャンス"},
    {"name": "ゴールド・ジョーカー", "alias": "ブラフ常習犯", "icon": "J", "stars": "★★★★★☆", "confidence": 0.80, "tier": "激アツ"},
    {"name": "ルーキー・シャッフル", "alias": "酔いどれの駆け出しディーラー", "icon": "★", "stars": "★★★★★★", "confidence": 0.95, "tier": "ほぼ確"},
]
NORMAL_RED_CUTIN_ON_HIT: float = 0.45
NORMAL_RED_CUTIN_ON_MISS: float = 0.25
NORMAL_RAINBOW_ROD_ON_HIT: float = 0.55


def normal_reach_hit_confidence(mode: str) -> float:
    miss_reach = NORMAL_REACH_MISS_PROBABILITIES.get(mode, NORMAL_REACH_MISS_PROBABILITIES["sakibare"])
    return 1.0 / (1.0 + (NORMAL_PROB_DENOM - 1) * miss_reach)


def _normal_fish_cue_weights(mode: str) -> Dict[str, List[float]]:
    confidence = [float(item["confidence"]) for item in NORMAL_FISH_CUE_SPECS]
    prior = normal_reach_hit_confidence(mode)
    # Choose the least concentrated distribution that preserves the reach prior
    # and gives every cue a nonzero chance to appear (maximum-entropy tilt).
    low, high = -100.0, 100.0
    for _ in range(100):
        tilt = (low + high) / 2.0
        raw = [math.exp(tilt * value) for value in confidence]
        total = sum(raw)
        mean = sum(weight * value for weight, value in zip(raw, confidence)) / total
        if mean < prior:
            low = tilt
        else:
            high = tilt
    raw = [math.exp(((low + high) / 2.0) * value) for value in confidence]
    total = sum(raw)
    marginal = [weight / total for weight in raw]
    return {
        "hit": [m * c / prior for m, c in zip(marginal, confidence)],
        "miss": [m * (1.0 - c) / (1.0 - prior) for m, c in zip(marginal, confidence)],
    }


NORMAL_FISH_CUE_WEIGHTS: Dict[str, Dict[str, List[float]]] = {
    mode: _normal_fish_cue_weights(mode) for mode in NORMAL_REACH_MISS_PROBABILITIES
}


def normal_red_cutin_confidence(mode: str, is_over_113: bool = False) -> float:
    if is_over_113:
        return 1.0
    prior = normal_reach_hit_confidence(mode)
    hit_signal = NORMAL_RED_CUTIN_ON_HIT
    miss_signal = NORMAL_RED_CUTIN_ON_MISS
    return prior * hit_signal / (prior * hit_signal + (1.0 - prior) * miss_signal)


def normal_fish_cue_appearance_probability(mode: str, cue_index: int) -> float:
    """Return the appearance probability of a cue conditional on a reach."""
    key = mode if mode in NORMAL_FISH_CUE_WEIGHTS else "sakibare"
    prior = normal_reach_hit_confidence(key)
    weights = NORMAL_FISH_CUE_WEIGHTS[key]
    return prior * weights["hit"][cue_index] + (1.0 - prior) * weights["miss"][cue_index]

# RUSH出玉振分け（特図2：150～1,500発 各10%、平均825発）
RUSH_PAYOUTS: List[int] = [150, 300, 450, 600, 750, 900, 1050, 1200, 1350, 1500]
# Push palette calibration: each tone appears equally often among push prompts;
# the displayed value is the conditional probability of a hit for that tone.
PUSH_SIGNAL_LEVELS: List[Dict[str, object]] = [
    {"key": "white", "label": "白", "confidence": 0.10},
    {"key": "red", "label": "赤", "confidence": 0.30},
    {"key": "gold", "label": "金", "confidence": 0.70},
    {"key": "rainbow", "label": "虹", "confidence": 0.90},
]
RUSH_PAYOUT_COLORS: Dict[int, Tuple[str, str]] = {
    150: ("紫", "#9b59b6"),
    300: ("ピンク", "#ff6b9d"),
    450: ("緑", "#2ecc71"),
    600: ("青", "#3498db"),
    750: ("橙", "#f39c12"),
    900: ("黄", "#f1c40f"),
    1050: ("水色", "#1abc9c"),
    1200: ("藍", "#3f51b5"),
    1350: ("紫紺", "#6c3483"),
    1500: ("赤・極", "#ff1744"),
}

# 保留色の表示信頼度は指定の5段階。出現割合を調整して加重平均1/32を維持。
# 6種類の宝石保留。ルビー（赤）は70%、シトリン（金）は90%の演出信頼度。
# 出現割合は全体の加重平均が従来どおり1/32になるよう正規化する。
_RESERVE_BASE_NONWHITE = [0.0170, 0.0055, 0.0020, 0.0010, 0.0005]
_RESERVE_CONFIDENCES = [0.01, 0.15, 0.45, 0.70, 0.90, 1.00]
_RESERVE_SCALE = (1 / RUSH_PROB_DENOM - _RESERVE_CONFIDENCES[0]) / (
    sum(w * p for w, p in zip(_RESERVE_BASE_NONWHITE, _RESERVE_CONFIDENCES[1:]))
    - sum(_RESERVE_BASE_NONWHITE) * _RESERVE_CONFIDENCES[0]
)
_RESERVE_PROBABILITIES = [
    1 - sum(_RESERVE_BASE_NONWHITE) * _RESERVE_SCALE,
    *[weight * _RESERVE_SCALE for weight in _RESERVE_BASE_NONWHITE],
]
RESERVE_COLOR_SPECS: List[Dict[str, object]] = [
    {"key": "white", "label": "白", "hex": "#e2e8f0", "prob": _RESERVE_PROBABILITIES[0], "hit_rate": 0.01},
    {"key": "blue",  "label": "青", "hex": "#38bdf8", "prob": _RESERVE_PROBABILITIES[1], "hit_rate": 0.15},
    {"key": "green", "label": "緑", "hex": "#4ade80", "prob": _RESERVE_PROBABILITIES[2], "hit_rate": 0.45},
    {"key": "red",   "label": "赤", "hex": "#fb7185", "prob": _RESERVE_PROBABILITIES[3], "hit_rate": 0.70},
    {"key": "gold",  "label": "金", "hex": "#fbbf24", "prob": _RESERVE_PROBABILITIES[4], "hit_rate": 0.90},
    {"key": "rainbow", "label": "虹", "hex": "#c084fc", "prob": _RESERVE_PROBABILITIES[5], "hit_rate": 1.00},
]

# 専用演出条件付き確率: P(演出|当たり)=1/2, P(演出|ハズレ)=1/62 -> 事後信頼度50%
SPECIAL_EVENT_HIT_PROB: float = 0.5
SPECIAL_EVENT_MISS_PROB: float = 1.0 / 62.0


def get_push_signal_tone_weights(is_hit: bool) -> List[float]:
    """Return calibrated tone probabilities conditional on the push prompt."""
    return [
        float(level["confidence"]) / 2.0 if is_hit
        else (1.0 - float(level["confidence"])) / 2.0
        for level in PUSH_SIGNAL_LEVELS
    ]

# 21段階 RANK 定義（F ～ SSS+）
RANK_BORDERS: List[Tuple[int, str]] = [
    (300, "F"),
    (600, "E"),
    (900, "D"),
    (1200, "C"),
    (1500, "CC"),
    (1800, "CCC"),
    (2700, "B"),
    (3600, "BB"),
    (4800, "BBB"),
    (6300, "A"),
    (8400, "A+"),
    (10500, "AA"),
    (12900, "AA+"),
    (15600, "AAA"),
    (18900, "AAA+"),
    (22500, "S"),
    (27000, "S+"),
    (32400, "SS"),
    (39900, "SS+"),
    (44700, "SSS"),
    (52200, "SSS+"),
]


def get_normal_first_hit_payout(spins: int) -> int:
    s = max(1, int(spins))
    for low, high, payout in NORMAL_FIRST_HIT_TABLE:
        if low <= s <= high:
            return payout
    return 3000


def get_rank(total_pt: int) -> str:
    rank = "F"
    for border, label in RANK_BORDERS:
        if total_pt >= border:
            rank = label
        else:
            break
    return rank


def calc_theoretical_normal_avg() -> float:
    p = 1.0 / NORMAL_PROB_DENOM
    q = 1.0 - p
    expected = 0.0
    for n in range(1, 2000):
        prob_n = (q ** (n - 1)) * p
        expected += prob_n * get_normal_first_hit_payout(n)
    return expected


THEORETICAL_NORMAL_AVG: float = calc_theoretical_normal_avg()
THEORETICAL_RUSH_AVG: float = EXPECTED_RUSH_HITS * 825.0
THEORETICAL_TOTAL_AVG: float = THEORETICAL_NORMAL_AVG + THEORETICAL_RUSH_AVG
