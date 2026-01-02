"""
競馬ゲーム - 馬生産システム
馬の購入・作成・調教関連のロジックを管理
"""

import random
import time
from typing import Dict, Any, List, Optional, Tuple

class RaritySystem:
    """レアリティシステムの管理"""
    
    # レアリティ定義
    RARITIES = {
        'ノーマル': {'overall_bonus': 0, 'display_name': 'ノーマル', 'color': '#888888'},
        'R': {'overall_bonus': 1, 'display_name': 'レア', 'color': '#4CAF50'},
        'SR': {'overall_bonus': 2, 'display_name': 'スーパーレア', 'color': '#2196F3'},
        'SSR': {'overall_bonus': 3, 'display_name': 'スーパースーパーレア', 'color': '#FF9800'},
        'UR': {'overall_bonus': 4, 'display_name': 'ウルトラレア', 'color': '#E91E63'}
    }
    
    @classmethod
    def get_rarity_bonus(cls, rarity: str) -> int:
        """レアリティに基づく総合力ボーナスを取得"""
        return cls.RARITIES.get(rarity, cls.RARITIES['ノーマル'])['overall_bonus']
    
    @classmethod
    def get_rarity_info(cls, rarity: str) -> Dict[str, Any]:
        """レアリティ情報を取得"""
        return cls.RARITIES.get(rarity, cls.RARITIES['ノーマル'])
    
    @classmethod
    def determine_inheritance_rarity(cls, stallion_rarity: str, mare_rarity: str, stallion_origin: str = 'unknown', mare_origin: str = 'unknown') -> str:
        """両親のレアリティから仔馬のレアリティを決定（G1報酬馬は特別ルール）"""
        stallion_bonus = cls.get_rarity_bonus(stallion_rarity)
        mare_bonus = cls.get_rarity_bonus(mare_rarity)
        
        # G1報酬馬がいる場合はその馬のレアリティを必ず継承
        if stallion_origin == 'reward' and mare_origin == 'reward':
            # 両方が報酬馬の場合はより高い方を選択
            if stallion_bonus >= mare_bonus:
                return stallion_rarity
            else:
                return mare_rarity
        elif stallion_origin == 'reward':
            # 種牛馬が報酬馬の場合
            return stallion_rarity
        elif mare_origin == 'reward':
            # 繁殖牘馬が報酬馬の場合
            return mare_rarity
        
        # 通常の継承ルール（50%の確率で高い方を継承）
        higher_bonus = max(stallion_bonus, mare_bonus)
        lower_bonus = min(stallion_bonus, mare_bonus)
        
        # 50%の確率で高い方のレアリティを継承
        inheritance_chance = random.random()
        
        if inheritance_chance <= 0.5:
            # 高い方のレアリティを継承
            base_bonus = higher_bonus
        else:
            # 低い方のレアリティを継承
            base_bonus = lower_bonus
        
        # 少しのランダム変動を追加（±0.2）
        random_factor = random.uniform(-0.2, 0.2)
        final_bonus = base_bonus + random_factor
        
        # レアリティ判定
        if final_bonus >= 3.5:
            return 'UR'
        elif final_bonus >= 2.5:
            return 'SSR'
        elif final_bonus >= 1.5:
            return 'SR'
        elif final_bonus >= 0.5:
            return 'R'
        else:
            return 'ノーマル'

class HiddenParameters:
    """隠しパラメータの管理"""
    
    @classmethod
    def calculate_total_bonus(cls, horse: Dict[str, Any]) -> float:
        """馬の隠しパラメータによる総合力ボーナスを計算"""
        rarity = horse.get('rarity', 'ノーマル')
        
        # レアリティによる基本ボーナス
        base_bonus = RaritySystem.get_rarity_bonus(rarity)
        
        return base_bonus
    
    @classmethod
    def get_effective_overall(cls, horse: Dict[str, Any]) -> float:
        """レアリティボーナスを含む実効総合力を取得"""
        # 現在の総合力を使用（調教による変更を反映）
        base_overall = horse.get('overall', 3.0)
        total_bonus = cls.calculate_total_bonus(horse)
        return round(base_overall + total_bonus, 1)
    
    @classmethod
    def get_display_info(cls, horse: Dict[str, Any]) -> Dict[str, Any]:
        """隠しパラメータの表示情報を取得"""
        rarity = horse.get('rarity', 'ノーマル')
        rarity_info = RaritySystem.get_rarity_info(rarity)
        total_bonus = cls.calculate_total_bonus(horse)
        base_overall = horse.get('overall', horse.get('initial_overall', 3.0))
        effective_overall = cls.get_effective_overall(horse)
        
        return {
            'rarity': rarity,
            'rarity_display': rarity_info['display_name'],
            'rarity_color': rarity_info['color'],
            'total_bonus': total_bonus,
            'base_overall': base_overall,
            'effective_overall': effective_overall,
            'origin': horse.get('origin', 'purchased'),

        }

class HorseFactory:
    """馬の作成を管理"""
    
    # 馬のタイプ別基本設定
    HORSE_TYPES = {
        'バランス': {
            'stats_base': {'スピード': 50, 'スタミナ': 50, 'コーナー': 50, '馬群突破': 50, '勝負根性': 50, '瞬発力': 50},
            'stat_variation': 10,
            'overall_base': 3.0,
            'price': 10000000
        },
        'スピード特化': {
            'stats_base': {'スピード': 65, 'スタミナ': 40, 'コーナー': 45, '馬群突破': 40, '勝負根性': 45, '瞬発力': 65},
            'stat_variation': 8,
            'overall_base': 3.2,
            'price': 12000000
        },
        'スタミナ特化': {
            'stats_base': {'スピード': 40, 'スタミナ': 65, 'コーナー': 50, '馬群突破': 45, '勝負根性': 60, '瞬発力': 40},
            'stat_variation': 8,
            'overall_base': 3.1,
            'price': 11000000
        }
    }
    
    @classmethod
    def create_horse(cls, horse_type: str, horse_name: str, gender: str, rarity: str = 'ノーマル', origin: str = 'purchased') -> Dict[str, Any]:
        """新しい馬を作成"""
        type_config = cls.HORSE_TYPES.get(horse_type, cls.HORSE_TYPES['バランス'])
        
        # ステータス生成
        stats = {}
        for stat_name, base_value in type_config['stats_base'].items():
            variation = random.randint(-type_config['stat_variation'], type_config['stat_variation'])
            stats[stat_name] = max(30, min(100, base_value + variation))
        
        # 基本総合値計算（レアリティボーナスは別管理）
        overall_variation = random.uniform(-0.3, 0.3)
        base_overall = max(2.0, min(5.0, type_config['overall_base'] + overall_variation))
        
        # 表示用の最終総合値（レアリティボーナス含む）
        rarity_bonus = RaritySystem.get_rarity_bonus(rarity)
        final_overall = base_overall + rarity_bonus
        

        
        horse_data = {
            'name': horse_name,
            'price': type_config['price'],
            'gender': gender,
            'age': 0,
            'stats': stats,
            'overall': round(base_overall, 1),  # 基本総合値のみ
            'initial_overall': round(base_overall, 1),
            'effective_overall': round(final_overall, 1),  # レアリティボーナス含む実効値
            'wins': 0,
            'races': 0,
            'max_races': 30,
            'can_train': True,
            'retired': False,
            'race_class': '新馬戦',
            'g3_wins': 0,
            'g2_wins': 0,
            'breeding_count': 5,
            # 隠しパラメータ
            'rarity': rarity,
            'origin': origin,
            'hidden_params': HiddenParameters.get_display_info({
                'rarity': rarity,
                'origin': origin,
                'overall': base_overall
            })
        }
        
        return horse_data

    @classmethod
    def get_available_types(cls) -> List[str]:
        """利用可能な馬のタイプを取得"""
        return list(cls.HORSE_TYPES.keys())

    @classmethod
    def get_type_info(cls, horse_type: str) -> Optional[Dict[str, Any]]:
        """馬タイプの詳細情報を取得"""
        return cls.HORSE_TYPES.get(horse_type)


class NameGenerator:
    """馬名生成を管理"""
    
    # ファイルパス
    NAMES_FIRST_FILE = 'horse_names_first.txt'
    NAMES_SECOND_FILE = 'horse_names_second.txt'
    
    # キャッシュ用リスト
    _katakana_words_first = None
    _katakana_words_second = None
    
    @classmethod
    def _load_name_lists(cls):
        """テキストファイルから馬名リストを読み込み"""
        import os
        
        if cls._katakana_words_first is None:
            try:
                with open(cls.NAMES_FIRST_FILE, 'r', encoding='utf-8') as f:
                    cls._katakana_words_first = [line.strip() for line in f if line.strip()]
            except FileNotFoundError:
                # フォールバック用デフォルトリスト
                cls._katakana_words_first = [
                    'ゴールド', 'シルバー', 'ダイヤ', 'ルビー', 'エメラルド', 'スター',
                    'サン', 'ムーン', 'ロイヤル', 'ノーブル', 'マジック', 'ミラクル'
                ]
        
        if cls._katakana_words_second is None:
            try:
                with open(cls.NAMES_SECOND_FILE, 'r', encoding='utf-8') as f:
                    cls._katakana_words_second = [line.strip() for line in f if line.strip()]
            except FileNotFoundError:
                # フォールバック用デフォルトリスト
                cls._katakana_words_second = [
                    'キング', 'クイーン', 'プリンス', 'プリンセス', 'ヒーロー', 'チャンピオン',
                    'レジェンド', 'ミラクル', 'ドリーム', 'ホープ', 'スター', 'ダンサー'
                ]
    
    @classmethod
    def generate_random_name(cls) -> str:
        """ランダムな英単語カタカナ2語組み合わせ馬名を生成"""
        cls._load_name_lists()
        
        first_word = random.choice(cls._katakana_words_first)
        second_word = random.choice(cls._katakana_words_second)
        return f'{first_word}{second_word}'
    
    @classmethod
    def generate_name_with_prefix(cls, prefix: str = None, position: str = 'first') -> str:
        """冠名付きの馬名を生成"""
        cls._load_name_lists()
        
        if not prefix:
            # 冠名がない場合は通常の生成
            return cls.generate_random_name()
        
        if position == 'first':
            # 前半に冠名：冠名 + 後半部分
            second_word = random.choice(cls._katakana_words_second)
            return f'{prefix}{second_word}'
        else:
            # 後半に冠名：前半部分 + 冠名
            first_word = random.choice(cls._katakana_words_first)
            return f'{first_word}{prefix}'

    @classmethod
    def add_name_parts(cls, prefixes: List[str] = None, suffixes: List[str] = None) -> None:
        """下位互換のためのダミー関数"""
        pass


class TrainingSystem:
    """調教システムを管理"""
    
    # 調教成功確率設定
    SUCCESS_RATES = {
        'normal': {'成功': 20, '大成功': 50, '完璧': 30},
        'perfect_partner': {'完璧': 100}  # 完璧な調教パートナー効果中
    }
    
    # 調教効果設定
    TRAINING_EFFECTS = {
        'スピード': {'スピード': 8, '瞬発力': 2},
        'スタミナ': {'スタミナ': 8, 'スピード': 2},
        'コーナー': {'コーナー': 8, '馬群突破': 2},
        '馬群突破': {'馬群突破': 8, 'コーナー': 2},
        '勝負根性': {'勝負根性': 8, '瞬発力': 2},
        '瞬発力': {'瞬発力': 8, '勝負根性': 2}
    }
    
    # 成功タイプごとの倍率
    SUCCESS_MULTIPLIERS = {
        '成功': 1.0,
        '大成功': 1.5,
        '完璧': 2.0
    }
    
    # 総合値上昇量
    OVERALL_INCREASES = {
        '成功': 0.2,
        '大成功': 0.4,
        '完璧': 0.7
    }
    
    @classmethod
    def determine_success_type(cls, game_data: Dict[str, Any]) -> Tuple[str, float]:
        """調教成功タイプを決定"""
        # 完璧な調教パートナーアイテム効果をチェック
        items = game_data.get('items', [])
        
        if cls._is_perfect_partner_active(items):
            return '完璧', cls.SUCCESS_MULTIPLIERS['完璧']
        
        # 通常の調教判定
        success_rate = random.randint(1, 100)
        if success_rate <= cls.SUCCESS_RATES['normal']['成功']:
            return '成功', cls.SUCCESS_MULTIPLIERS['成功']
        elif success_rate <= cls.SUCCESS_RATES['normal']['成功'] + cls.SUCCESS_RATES['normal']['大成功']:
            return '大成功', cls.SUCCESS_MULTIPLIERS['大成功']
        else:
            return '完璧', cls.SUCCESS_MULTIPLIERS['完璧']
    
    @classmethod
    def _is_perfect_partner_active(cls, items: List[Dict[str, Any]]) -> bool:
        """完璧な調教パートナーが有効かチェック（リアルタイム）"""
        import time
        current_time = time.time()
        
        for item in items:
            if item.get('type') == 'training_partner' and item.get('active', False):
                start_time = item.get('start_time', 0)
                duration_seconds = item.get('duration', 3) * 3600  # 時間を秒に変換
                elapsed_time = current_time - start_time
                
                if elapsed_time < duration_seconds:
                    # 残り時間を更新
                    remaining_seconds = duration_seconds - elapsed_time
                    item['remaining_minutes'] = int(remaining_seconds / 60)
                    return True
                else:
                    # 時間切れでアイテムを停止
                    item['active'] = False
                    item['remaining_minutes'] = 0
                    item['start_time'] = 0
        return False
    
    @classmethod
    def apply_training(cls, horse: Dict[str, Any], training_type: str, success_type: str, multiplier: float) -> List[str]:
        """調教効果を適用"""
        effects = cls.TRAINING_EFFECTS.get(training_type, {})
        increased_stats = []
        
        # 能力値更新
        for stat, increase in effects.items():
            if stat in horse['stats']:
                actual_increase = int(increase * multiplier)
                horse['stats'][stat] = min(200, horse['stats'][stat] + actual_increase)
                increased_stats.append(f"{stat}+{actual_increase}")
        
        # 総合値更新（基本総合力と実効総合力両方を更新）
        overall_increase = cls.OVERALL_INCREASES[success_type]
        horse['overall'] = min(30, horse['overall'] + overall_increase)
        
        # 実効総合力を再計算して更新（レアリティボーナスを含む）
        effective_overall = HiddenParameters.get_effective_overall(horse)
        horse['effective_overall'] = min(30, effective_overall)  # 上限30で制限
        
        increased_stats.append(f"総合値+{overall_increase:.1f}")
        
        return increased_stats


class HorseProductionSystem:
    """馬生産システム全体を管理するメインクラス"""
    
    @classmethod
    def purchase_horse(cls, game_data: Dict[str, Any], horse_name: str, horse_type: str, gender: str) -> Dict[str, Any]:
        """馬を購入"""
        # 既に馬を所持しているかチェック
        if game_data['horse'] is not None:
            return {'success': False, 'message': '既に馬を所持しています。'}
        
        # 馬名が空の場合は自動生成
        if not horse_name or not horse_name.strip():
            horse_name = NameGenerator.generate_random_name()
            print(f"Debug: 自動生成された馬名: {horse_name}")  # デバッグログ
        
        # 馬を作成（購入の場合はノーマルレアリティ）
        horse = HorseFactory.create_horse(horse_type, horse_name, gender, 'ノーマル', 'purchased')
        game_data['horse'] = horse
        
        return {
            'success': True,
            'message': f'{horse_name}を購入しました！',
            'horse': horse
        }
    
    @classmethod
    def execute_training(cls, game_data: Dict[str, Any], training_type: str) -> Dict[str, Any]:
        """調教を実行"""
        horse = game_data['horse']
        
        # 馬を所持しているかチェック
        if horse is None:
            return {'success': False, 'message': '馬を購入してください。'}
        
        # 調教可能かチェック
        if not horse.get('can_train', True):
            return {'success': False, 'message': 'レース後でないと調教できません。'}
        
        # 調教成功判定
        success_type, multiplier = TrainingSystem.determine_success_type(game_data)
        
        # 調教効果適用
        increased_stats = TrainingSystem.apply_training(horse, training_type, success_type, multiplier)
        
        # 隠しパラメータの表示情報を更新
        horse['hidden_params'] = HiddenParameters.get_display_info(horse)
        
        # 状態更新
        horse['can_train'] = False
        game_data['day'] += 1
        horse['age'] += 1
        
        # 調教履歴に追加
        training_record = {
            'day': game_data['day'],
            'type': training_type,
            'success': success_type,
            'effects': increased_stats
        }
        game_data['training_history'].append(training_record)
        
        return {
            'success': True,
            'message': f'{training_type}調教{success_type}！',
            'result': training_record,
            'horse': horse,
            'day': game_data['day']
        }
    
    @classmethod
    def get_horse_types_info(cls) -> Dict[str, Any]:
        """利用可能な馬タイプの情報を取得"""
        return {
            'available_types': HorseFactory.get_available_types(),
            'type_details': {horse_type: HorseFactory.get_type_info(horse_type) 
                           for horse_type in HorseFactory.get_available_types()}
        }
    
    @classmethod
    def validate_horse_purchase(cls, horse_name: str, horse_type: str, gender: str) -> Tuple[bool, Optional[str]]:
        """馬購入の事前検証"""
        # 馬タイプの存在確認
        if horse_type not in HorseFactory.get_available_types():
            return False, '無効な馬タイプです。'
        
        # 性別の確認
        if gender not in ['牡', '牝']:
            return False, '無効な性別です。'
        
        # 馬名の長さチェック（将来的な拡張）
        if len(horse_name.strip()) > 20:
            return False, '馬名が長すぎます（20文字以内）。'
        
        return True, None

# 将来的な拡張のための関数群
def calculate_breeding_potential(horse: Dict[str, Any]) -> float:
    """繁殖ポテンシャルを計算（将来的な機能）"""
    # 血統、戦績、能力値を考慮した繁殖価値計算
    return horse['overall'] + (horse['wins'] * 0.1)

def apply_special_training_effects(horse: Dict[str, Any], training_type: str) -> None:
    """特別な調教効果を適用（将来的な機能）"""
    # 特別な調教施設や条件による追加効果
    pass

def generate_themed_name(theme: str) -> str:
    """テーマに基づいた馬名生成（将来的な機能）"""
    # 季節、血統、特定テーマに基づいた馬名生成
    return NameGenerator.generate_random_name()