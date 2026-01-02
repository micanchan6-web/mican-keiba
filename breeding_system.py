"""
競馬ゲーム - 繁殖システム
繁殖関連のロジックを管理
"""

import random
from typing import Dict, Any, List, Optional, Tuple
from horse_production import RaritySystem, HiddenParameters

class BreedingCalculator:
    """繁殖計算を管理"""
    
    # 繁殖時の能力値範囲
    STAT_RANGES = {
        'min': 30,
        'max': 100,
        'parent_influence': 0.7,  # 親の影響度
        'random_factor': 0.3      # ランダム要素
    }
    
    # 総合値制限
    OVERALL_LIMITS = {
        'initial_max': 11.0,    # 初期生成時の上限
        'display_max': 30.0     # 表示上の上限
    }

    @classmethod
    def calculate_foal_stats(cls, stallion: Dict[str, Any], mare: Dict[str, Any]) -> Dict[str, int]:
        """仔馬のステータスを計算（常に平均50ベース）"""
        foal_stats = {}
        
        for stat_name in ['スピード', 'スタミナ', 'コーナー', '馬群突破', '勝負根性', '瞬発力']:
            # 平均50を基準にランダム変動（±10）
            base_value = 50
            variation = random.randint(-10, 10)
            
            # 最終ステータス計算
            final_stat = base_value + variation
            
            # 範囲制限
            final_stat = max(cls.STAT_RANGES['min'], min(cls.STAT_RANGES['max'], final_stat))
            foal_stats[stat_name] = final_stat
        
        return foal_stats

    @classmethod
    def calculate_foal_overall(cls, stallion: Dict[str, Any], mare: Dict[str, Any], foal_stats: Dict[str, int]) -> float:
        """仔馬の総合値を計算（勝利数と親馬総合値を考慮）"""
        # 親馬の現役時勝利数を取得
        stallion_wins = stallion.get('final_wins', stallion.get('wins', 0))
        mare_wins = mare.get('final_wins', mare.get('wins', 0))
        total_parent_wins = stallion_wins + mare_wins
        
        # 親馬の基本総合値を取得（生産時の基本総合値）
        stallion_base = stallion.get('initial_overall', stallion.get('overall', 3.0))
        mare_base = mare.get('initial_overall', mare.get('overall', 3.0))
        total_parent_base = stallion_base + mare_base
        
        # 基本総合値計算
        # 基本総合値 = 3.0 + (現役時の勝ち数 - 親馬生産時の基本総合値合計+4）×0.1 + ランダム変動（-0.5 ～ +0.5）
        base_value = 3.0
        wins_minus_penalty = (total_parent_wins - (total_parent_base + 4)) * 0.1
        variation = random.uniform(-0.5, 0.5)
        
        final_overall = base_value + wins_minus_penalty + variation
        
        # 範囲制限
        final_overall = min(final_overall, cls.OVERALL_LIMITS['initial_max'])
        final_overall = max(1.0, final_overall)  # 最低1.0
        
        return round(final_overall, 1)

    @classmethod
    def determine_foal_gender(cls) -> str:
        """仔馬の性別を決定"""
        return random.choice(['牡', '牝'])


class BreedingValidator:
    """繁殖の検証を管理"""
    
    @classmethod
    def validate_breeding(cls, stallion_name: str, mare_name: str, stallions: List[Dict], mares: List[Dict]) -> Tuple[bool, Optional[str], Optional[Dict], Optional[Dict]]:
        """繁殖の事前検証"""
        # 種牡馬の存在確認
        stallion = None
        for s in stallions:
            if s['name'] == stallion_name:
                stallion = s
                break
        
        if not stallion:
            return False, '指定された種牡馬が見つかりません。', None, None
        
        # 繁殖牝馬の存在確認
        mare = None
        for m in mares:
            if m['name'] == mare_name:
                mare = m
                break
        
        if not mare:
            return False, '指定された繁殖牝馬が見つかりません。', None, None
        
        # 種牡馬の繁殖可能回数チェック
        stallion_remaining = stallion.get('remaining_breedings', stallion.get('breeding_count', 0))
        if stallion_remaining <= 0:
            return False, f'{stallion_name} の繁殖可能回数が残っていません。', stallion, mare
        
        # 繁殖牝馬の繁殖可能回数チェック
        mare_remaining = mare.get('remaining_breedings', mare.get('breeding_count', 0))
        if mare_remaining <= 0:
            return False, f'{mare_name} の繁殖可能回数が残っていません。', stallion, mare
        
        return True, None, stallion, mare


class FoalCreator:
    """仔馬の作成を管理"""
    
    @classmethod
    def create_foal(cls, stallion: Dict[str, Any], mare: Dict[str, Any], foal_name: str, current_day: int) -> Dict[str, Any]:
        """仔馬を作成"""
        # ステータス計算
        foal_stats = BreedingCalculator.calculate_foal_stats(stallion, mare)
        
        # 基本総合値計算（親馬の勝利数と基本総合値を考慮）
        base_overall = BreedingCalculator.calculate_foal_overall(stallion, mare, foal_stats)
        
        # 性別決定
        foal_gender = BreedingCalculator.determine_foal_gender()
        
        # レアリティ継承計算（G1報酬馬の場合は特別ルール適用）
        stallion_rarity = stallion.get('rarity', 'ノーマル')
        mare_rarity = mare.get('rarity', 'ノーマル')
        stallion_origin = stallion.get('origin', 'unknown')
        mare_origin = mare.get('origin', 'unknown')
        
        foal_rarity = RaritySystem.determine_inheritance_rarity(
            stallion_rarity, mare_rarity, stallion_origin, mare_origin
        )
        
        # レアリティボーナス計算（表示専用）
        rarity_bonus = RaritySystem.get_rarity_bonus(foal_rarity)
        effective_overall = base_overall + rarity_bonus
        
        # 仔馬オブジェクト作成
        foal = {
            'name': foal_name,
            'gender': foal_gender,
            'age': 0,
            'stats': foal_stats,
            'overall': round(base_overall, 1),  # 基本総合値のみ（レアリティボーナス除く）
            'initial_overall': round(base_overall, 1),  # 基本総合値
            'effective_overall': round(effective_overall, 1),   # レアリティボーナス適用後の実効総合値
            'wins': 0,
            'races': 0,
            'max_races': 30,
            'birth_day': current_day,
            'stallion': stallion['name'],
            'mare': mare['name'],
            # 隠しパラメータ
            'rarity': foal_rarity,
            'origin': 'bred',
            'parent_rarities': {
                'stallion': stallion_rarity,
                'mare': mare_rarity
            },
            'hidden_params': HiddenParameters.get_display_info({
                'rarity': foal_rarity, 
                'origin': 'bred',
                'overall': base_overall
            })
        }
        
        return foal

    @classmethod
    def update_parent_breeding_counts(cls, stallion: Dict[str, Any], mare: Dict[str, Any]) -> None:
        """親の繁殖可能回数を更新"""
        # 種牡馬の繁殖回数を減らす
        if 'remaining_breedings' in stallion:
            stallion['remaining_breedings'] -= 1
        else:
            stallion['breeding_count'] = stallion.get('breeding_count', 0) - 1
        
        # 繁殖牝馬の繁殖回数を減らす
        if 'remaining_breedings' in mare:
            mare['remaining_breedings'] -= 1
        else:
            mare['breeding_count'] = mare.get('breeding_count', 0) - 1


class BreedingHorseManager:
    """繁殖馬の管理を行う"""
    
    @classmethod
    def add_breeding_horse(cls, game_data: Dict[str, Any], horse: Dict[str, Any]) -> str:
        """引退馬を繁殖馬として追加"""
        # 引退時の総合値と勝利数を記録
        horse['final_overall'] = horse['overall']
        horse['final_wins'] = horse['wins']  # 現役時の勝利数を保存
        horse['retired_day'] = game_data['day']
        
        # 繁殖可能回数を設定（報酬馬は1回、通常馬は5回）
        if horse.get('origin') == 'reward':
            horse['breeding_count'] = 1
            horse['remaining_breedings'] = 1
        else:
            horse['breeding_count'] = 5
            horse['remaining_breedings'] = 5
        
        # 隠しパラメータが存在しない場合はデフォルト値を設定
        if 'rarity' not in horse:
            horse['rarity'] = 'ノーマル'
        if 'origin' not in horse:
            horse['origin'] = 'retired'

        if 'hidden_params' not in horse:
            from horse_production import HiddenParameters
            horse['hidden_params'] = HiddenParameters.get_display_info(horse)
        
        if horse['gender'] == '牡':
            game_data['stallions'].append(horse)
            return f"{horse['name']} を種牡馬として登録しました。"
        else:
            game_data['broodmares'].append(horse)
            return f"{horse['name']} を繁殖牝馬として登録しました。"

    @classmethod
    def delete_breeding_horse(cls, game_data: Dict[str, Any], horse_name: str, horse_type: str) -> Tuple[bool, str]:
        """繁殖馬を削除"""
        if horse_type == 'stallion':
            original_count = len(game_data['stallions'])
            game_data['stallions'] = [s for s in game_data['stallions'] if s['name'] != horse_name]
            if len(game_data['stallions']) < original_count:
                return True, f"種牡馬 {horse_name} を削除しました。"
            else:
                return False, "指定された種牡馬が見つかりませんでした。"
        
        elif horse_type == 'mare':
            original_count = len(game_data['broodmares'])
            game_data['broodmares'] = [m for m in game_data['broodmares'] if m['name'] != horse_name]
            if len(game_data['broodmares']) < original_count:
                return True, f"繁殖牝馬 {horse_name} を削除しました。"
            else:
                return False, "指定された繁殖牝馬が見つかりませんでした。"
        
        else:
            return False, "無効な馬の種類です。"


class BreedingSystem:
    """繁殖システム全体を管理するメインクラス"""
    
    @classmethod
    def execute_breeding(cls, game_data: Dict[str, Any], stallion_name: str, mare_name: str, 
                        foal_name: str, name_generator_func) -> Dict[str, Any]:
        """繁殖を実行"""
        # 事前検証
        is_valid, error_message, stallion, mare = BreedingValidator.validate_breeding(
            stallion_name, mare_name, game_data['stallions'], game_data['broodmares']
        )
        
        if not is_valid:
            return {'success': False, 'message': error_message}
        
        # 仔馬名が空の場合はランダム生成
        if not foal_name:
            foal_name = name_generator_func()
        
        # 仔馬作成
        foal = FoalCreator.create_foal(stallion, mare, foal_name, game_data['day'])
        
        # 親の繁殖回数更新
        FoalCreator.update_parent_breeding_counts(stallion, mare)
        
        return {
            'success': True,
            'message': f'{stallion_name} と {mare_name} の仔馬 {foal_name} が誕生しました！',
            'foal': foal
        }

    @classmethod
    def get_breeding_summary(cls, game_data: Dict[str, Any]) -> Dict[str, Any]:
        """繁殖馬の概要を取得"""
        return {
            'stallion_count': len(game_data.get('stallions', [])),
            'mare_count': len(game_data.get('broodmares', [])),
            'stallions': game_data.get('stallions', []),
            'broodmares': game_data.get('broodmares', [])
        }

    @classmethod
    def get_breeding_statistics(cls, stallions: List[Dict], mares: List[Dict]) -> Dict[str, Any]:
        """繁殖統計情報を取得"""
        total_stallions = len(stallions)
        total_mares = len(mares)
        
        # 繁殖可能回数の統計
        stallion_breedings = sum(s.get('remaining_breedings', s.get('breeding_count', 0)) for s in stallions)
        mare_breedings = sum(m.get('remaining_breedings', m.get('breeding_count', 0)) for m in mares)
        
        return {
            'total_stallions': total_stallions,
            'total_mares': total_mares,
            'available_stallion_breedings': stallion_breedings,
            'available_mare_breedings': mare_breedings,
            'max_possible_breedings': min(stallion_breedings, mare_breedings)
        }

# 将来的な拡張のための関数群
def calculate_breeding_compatibility(stallion: Dict[str, Any], mare: Dict[str, Any]) -> float:
    """繁殖相性を計算（将来的な機能）"""
    # 血統相性、能力相性などを考慮した計算を実装予定
    return 1.0

def apply_breeding_bonus(foal: Dict[str, Any], bonus_type: str) -> None:
    """繁殖ボーナスを適用（将来的な機能）"""
    # 特別な繁殖条件や血統ボーナスを適用予定
    pass