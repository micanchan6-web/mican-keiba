"""
競馬ゲーム - 報酬設定ファイル
G1勝利報酬の確率や設定値を管理
"""

# G1勝利報酬の確率設定（%）
REWARD_RATES = {
    'UR': 2,    # UR繁殖馬の確率
    'SR': 25,   # SR繁殖馬の確率
    'CARD': 73  # 調教パートナーカードの確率
}

# UR繁殖馬の設定
UR_HORSE_SETTINGS = {
    'overall': 11.0,        # 総合値
    'wins': 30,             # 勝利数
    'races': 0,             # レース数（0で制限回避）
    'breeding_count': 5,    # 生産可能回数（実際は1回に制限される）
    'stat_min': 75,         # ステータス最小値
    'stat_max': 85,         # ステータス最大値
    'prefix': 'UR-'         # 名前のプレフィックス
}

# SR繁殖馬の設定
SR_HORSE_SETTINGS = {
    'overall': 10.5,        # 総合値
    'wins': 30,             # 勝利数
    'races': 0,             # レース数（0で制限回避）
    'breeding_count': 5,    # 生産可能回数（実際は1回に制限される）
    'stat_min': 73,         # ステータス最小値
    'stat_max': 82,         # ステータス最大値
    'prefix': 'SR-'         # 名前のプレフィックス
}

# 調教パートナーカードの設定
TRAINING_CARD_SETTINGS = {
    'name': '3時間調教完璧カード',
    'type': 'training_partner',
    'duration': 3,
    'effect': '完璧な調教効果'
}

# 馬名生成用の辞書
HORSE_NAME_PARTS = {
    'prefixes': ['ホープ', 'スター', 'ゴールド', 'シルバー', 'ダイヤ', 'ルビー', 'エメラルド', 'サファイア'],
    'suffixes': ['キング', 'クイーン', 'プリンス', 'プリンセス', 'チャンピオン', 'ヒーロー', 'レジェンド', 'ミラクル']
}

# 将来的な拡張用設定
FUTURE_REWARDS = {
    # 例: SSR繁殖馬（0.5%確率）
    # 'SSR': {
    #     'rate': 0.5,
    #     'overall': 11.5,
    #     'wins': 50,
    #     'prefix': 'SSR-'
    # }
}