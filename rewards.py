"""
競馬ゲーム - 報酬システム
G1勝利時の報酬ガチャを管理
"""

import random
from typing import Dict, Any, Optional
from reward_config import (
    REWARD_RATES, UR_HORSE_SETTINGS, SR_HORSE_SETTINGS, 
    TRAINING_CARD_SETTINGS, HORSE_NAME_PARTS
)
from horse_production import RaritySystem, HiddenParameters

def generate_random_horse_name() -> str:
    """ランダムな馬名を生成"""
    prefixes = HORSE_NAME_PARTS['prefixes']
    suffixes = HORSE_NAME_PARTS['suffixes']
    return random.choice(prefixes) + random.choice(suffixes)

class G1RewardSystem:
    """G1勝利報酬システム"""
    
    @classmethod
    def determine_reward_type(cls) -> str:
        """報酬タイプを確率に基づいて決定"""
        roll = random.randint(1, 100)
        
        if roll <= REWARD_RATES['UR']:
            return 'UR'
        elif roll <= REWARD_RATES['UR'] + REWARD_RATES['SR']:
            return 'SR'
        else:
            return 'CARD'
    
    @classmethod
    def create_breeding_horse(cls, settings: Dict[str, Any], current_day: int, rarity: str) -> Dict[str, Any]:
        """繁殖馬を作成"""
        horse_name = settings['prefix'] + generate_random_horse_name()
        gender = random.choice(['牡', '牝'])
        
        # ステータス生成
        stats = {}
        for stat in ['スピード', 'スタミナ', 'コーナー', '馬群突破', '勝負根性', '瞬発力']:
            stats[stat] = random.randint(settings['stat_min'], settings['stat_max'])
        
        # レアリティボーナスを適用した総合値
        base_overall = settings['overall']
        rarity_bonus = RaritySystem.get_rarity_bonus(rarity)
        final_overall = base_overall + rarity_bonus
        

        
        horse_data = {
            'name': horse_name,
            'gender': gender,
            'age': 0,
            'stats': stats,
            'overall': final_overall,
            'initial_overall': base_overall,
            'final_overall': final_overall,
            'wins': settings['wins'],
            'races': settings['races'],
            'breeding_count': 1,  # 報酬馬は生産可能回数を1回に制限
            'retired_day': current_day,
            # 隠しパラメータ
            'rarity': rarity,
            'origin': 'reward',
            'hidden_params': HiddenParameters.get_display_info({
                'rarity': rarity, 
                'origin': 'reward'
            })
        }
        
        return horse_data
    
    @classmethod
    def process_g1_reward(cls, game_data: Dict[str, Any]) -> str:
        """G1勝利報酬を処理し、メッセージを返す"""
        reward_type = cls.determine_reward_type()
        
        if reward_type == 'UR':
            return cls._process_ur_reward(game_data)
        elif reward_type == 'SR':
            return cls._process_sr_reward(game_data)
        else:
            return cls._process_card_reward(game_data)
    
    @classmethod
    def _process_ur_reward(cls, game_data: Dict[str, Any]) -> str:
        """UR繁殖馬報酬を処理"""
        horse = cls.create_breeding_horse(UR_HORSE_SETTINGS, game_data['day'], 'UR')
        
        if horse['gender'] == '牡':
            game_data['stallions'].append(horse)
            return f'超特別報酬！初期値 {UR_HORSE_SETTINGS["overall"]}・勝利数 {UR_HORSE_SETTINGS["wins"]} のUR種牡馬 {horse["name"]} を獲得しました！'
        else:
            game_data['broodmares'].append(horse)
            return f'超特別報酬！初期値 {UR_HORSE_SETTINGS["overall"]}・勝利数 {UR_HORSE_SETTINGS["wins"]} のUR繁殖牝馬 {horse["name"]} を獲得しました！'
    
    @classmethod
    def _process_sr_reward(cls, game_data: Dict[str, Any]) -> str:
        """SR繁殖馬報酬を処理"""
        horse = cls.create_breeding_horse(SR_HORSE_SETTINGS, game_data['day'], 'SR')
        
        if horse['gender'] == '牡':
            game_data['stallions'].append(horse)
            return f'特別報酬！初期値 {SR_HORSE_SETTINGS["overall"]}・勝利数 {SR_HORSE_SETTINGS["wins"]} のSR種牡馬 {horse["name"]} を獲得しました！'
        else:
            game_data['broodmares'].append(horse)
            return f'特別報酬！初期値 {SR_HORSE_SETTINGS["overall"]}・勝利数 {SR_HORSE_SETTINGS["wins"]} のSR繁殖牝馬 {horse["name"]} を獲得しました！'
    
    @classmethod
    def _process_card_reward(cls, game_data: Dict[str, Any]) -> str:
        """調教パートナーカード報酬を処理"""
        if 'items' not in game_data:
            game_data['items'] = []
        
        game_data['items'].append(TRAINING_CARD_SETTINGS.copy())
        return f'特別報酬！{TRAINING_CARD_SETTINGS["name"]}を獲得しました！'

# 将来的な拡張のための関数群
def add_new_reward_type(reward_name: str, probability: int, config: Dict[str, Any]) -> None:
    """新しい報酬タイプを追加する際の拡張ポイント"""
    # 将来的に新しい報酬タイプを追加する場合はここを拡張
    # reward_config.pyのFUTURE_REWARDSを更新して使用
    pass

def get_reward_statistics() -> Dict[str, Any]:
    """報酬統計情報を取得（将来的な機能）"""
    return {
        'reward_rates': REWARD_RATES,
        'ur_settings': UR_HORSE_SETTINGS,
        'sr_settings': SR_HORSE_SETTINGS,
        'card_settings': TRAINING_CARD_SETTINGS
    }

def update_reward_rates(new_rates: Dict[str, int]) -> bool:
    """報酬確率を動的に更新（将来的な機能）"""
    # 現在は設定ファイルを直接編集する必要があります
    # 将来的にはデータベースやAPIを通じて動的更新可能
    total = sum(new_rates.values())
    if total == 100:
        # ここで設定を更新する処理を実装
        return True
    return False