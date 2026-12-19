from __future__ import annotations
from datetime import datetime, timezone, timedelta
from typing import Dict, Any
import numpy as np
from src.spec import (
    NORMAL_PROB_DENOM,
    RUSH_PROB_DENOM,
    ST_SPINS,
    RUSH_PAYOUTS,
    RANK_BORDERS,
)

JST = timezone(timedelta(hours=9))


def run_million_simulation(trials: int = 1_000_000, seed: int = 20261210) -> Dict[str, Any]:
    """
    1試行 = 通常時初当たり1回 + RUSH終了まで を NumPy で100万件自動シミュレーション。
    """
    rng = np.random.default_rng(seed)

    # 1. 通常時初当たり回転数（幾何分布: 1, 2, ...）
    normal_spins = rng.geometric(p=1.0 / NORMAL_PROB_DENOM, size=trials)

    # 回転数帯から初当たり出玉をベクトル化変換
    bins = np.array([5, 11, 17, 24, 33, 44, 58, 78, 112], dtype=np.int64)
    idx = np.digitize(normal_spins, bins, right=True)
    payout_map = np.array([300, 600, 900, 1200, 1500, 1800, 2100, 2400, 2700, 3000], dtype=np.int64)
    first_payouts = payout_map[idx]

    # 2. RUSH継続回数（各ST80回転の継続率 c = 1 - (31/32)^80 -> 終了までの当たり回数は幾何分布-1）
    c = 1.0 - ((RUSH_PROB_DENOM - 1) / RUSH_PROB_DENOM) ** ST_SPINS
    rush_hits = rng.geometric(p=1.0 - c, size=trials) - 1

    # 3. RUSH出玉（各当たりが 150～1,500発の10種一様分布）
    total_rush_hits = int(rush_hits.sum())
    all_rush_payouts = rng.choice(np.array(RUSH_PAYOUTS, dtype=np.int64), size=total_rush_hits)

    # 試行ごとにRUSH出玉を合算
    rush_payout_sums = np.zeros(trials, dtype=np.int64)
    non_zero_mask = rush_hits > 0
    if np.any(non_zero_mask):
        splits = np.cumsum(rush_hits[non_zero_mask])[:-1]
        grouped = np.add.reduceat(all_rush_payouts, np.r_[0, splits])
        rush_payout_sums[non_zero_mask] = grouped

    total_payouts = first_payouts + rush_payout_sums

    # 4. 21段階 RANK 集計（負数は対象外、F -> SSS+）
    rank_counts = count_rank_distribution(total_payouts)
    rank_labels = [label for _, label in RANK_BORDERS]

    return {
        "trials": trials,
        "seed": seed,
        "executed_at": datetime.now(JST).strftime("%Y-%m-%d %H:%M:%S JST"),
        "avg_total_payout": float(np.mean(total_payouts)),
        "avg_rush_payout": float(np.mean(rush_payout_sums)),
        "avg_rush_hits": float(np.mean(rush_hits)),
        "max_total_payout": int(np.max(total_payouts)),
        "over_10k_rate": float(np.mean(rush_payout_sums >= 10000) * 100.0),
        "rank_labels": rank_labels,
        "rank_counts": rank_counts.tolist(),
    }


def count_rank_distribution(total_payouts: np.ndarray) -> np.ndarray:
    """集計対象外の負数を除き、RANK_BORDERSの順に件数を返す。"""
    values = np.asarray(total_payouts, dtype=np.int64)
    values = values[values >= 0]
    borders = np.array([border for border, _ in RANK_BORDERS[1:]], dtype=np.int64)
    rank_indices = np.digitize(values, borders, right=False)
    return np.bincount(rank_indices, minlength=len(RANK_BORDERS))
