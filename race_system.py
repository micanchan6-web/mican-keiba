"""
競馬ゲーム - レースシステム
レース関連のロジックを管理
"""

import random
from typing import Dict, Any, List, Optional, Tuple

class RaceClass:
    """レースクラス情報を管理"""
    
    # レースクラス定義
    RACE_CLASSES = [
        {'name': '新馬戦', 'min_wins': 0, 'max_wins': 0, 'grade': 'maiden', 'base_prize': [3000000, 2000000, 1000000, 500000, 300000]},
        {'name': '未勝利戦', 'min_wins': 0, 'max_wins': 0, 'grade': 'maiden', 'base_prize': [3500000, 2500000, 1200000, 600000, 400000]},
        {'name': '1勝クラス', 'min_wins': 1, 'max_wins': 1, 'grade': 'allowance', 'base_prize': [5000000, 3500000, 2000000, 1000000, 500000]},
        {'name': '2勝クラス', 'min_wins': 2, 'max_wins': 2, 'grade': 'allowance', 'base_prize': [7000000, 5000000, 3000000, 1500000, 700000]},
        {'name': '3勝クラス', 'min_wins': 3, 'max_wins': 3, 'grade': 'allowance', 'base_prize': [10000000, 7000000, 4000000, 2000000, 1000000]},
        {'name': 'OP', 'min_wins': 4, 'max_wins': 999, 'grade': 'open', 'base_prize': [15000000, 10000000, 6000000, 3000000, 1500000]},
        {'name': 'G3', 'min_wins': 5, 'max_wins': 999, 'grade': 'graded', 'base_prize': [25000000, 15000000, 10000000, 5000000, 2500000]},
        {'name': 'G2', 'min_wins': 6, 'max_wins': 999, 'grade': 'graded', 'base_prize': [40000000, 25000000, 15000000, 8000000, 4000000]},
        {'name': 'G1', 'min_wins': 7, 'max_wins': 999, 'grade': 'graded', 'base_prize': [100000000, 60000000, 40000000, 20000000, 10000000]},
    ]

    @classmethod
    def get_available_races(cls, horse: Dict[str, Any]) -> List[Dict[str, Any]]:
        """馬が出走可能なレースクラスのリストを返す"""
        available_races = []
        horse_wins = horse['wins']
        
        for race_class in cls.RACE_CLASSES:
            if cls.can_enter_race(horse, race_class):
                available_races.append(race_class)
        
        return available_races

    @classmethod
    def can_enter_race(cls, horse: Dict[str, Any], race_class: Dict[str, Any]) -> bool:
        """馬が特定のレースに出走可能かチェック"""
        horse_wins = horse['wins']
        
        # 新馬戦は0戦0勝のみ
        if race_class['name'] == '新馬戦':
            return horse['races'] == 0 and horse_wins == 0
        
        # 未勝利戦は1戦以上で0勝
        if race_class['name'] == '未勝利戦':
            return horse['races'] > 0 and horse_wins == 0
        
        # 1-3勝クラスは該当勝利数のみ
        if race_class['name'] in ['1勝クラス', '2勝クラス', '3勝クラス']:
            target_wins = int(race_class['name'][0])
            return horse_wins == target_wins
        
        # OPは4勝以上
        if race_class['name'] == 'OP':
            return horse_wins >= 4
        
        # G3は5勝以上
        if race_class['name'] == 'G3':
            return horse_wins >= 5
        
        # G2は6勝以上 + G3勝利経験必須
        if race_class['name'] == 'G2':
            return horse_wins >= 6 and horse.get('g3_wins', 0) > 0
        
        # G1は7勝以上 + G2勝利経験必須
        if race_class['name'] == 'G1':
            return horse_wins >= 7 and horse.get('g2_wins', 0) > 0
        
        return False

    @classmethod
    def get_race_by_name(cls, race_name: str) -> Optional[Dict[str, Any]]:
        """レース名からレースクラス情報を取得"""
        for race_class in cls.RACE_CLASSES:
            if race_class['name'] == race_name:
                return race_class
        return None


class RaceSimulator:
    """レースシミュレーションを管理"""
    
    @classmethod
    def calculate_performance(cls, horse: Dict[str, Any]) -> float:
        """馬の能力に基づいてレース性能を計算"""
        # 実効総合値（レアリティボーナス含む）をメインとした性能計算
        from horse_production import HiddenParameters
        effective_overall = HiddenParameters.get_effective_overall(horse)
        base_performance = effective_overall * 50  # 実効総合値1につき50ポイント
        
        # 能力値による補正（総合値の20%程度の影響）
        stats_bonus = sum(horse['stats'].values()) * 0.2
        
        # ランダム要素
        random_factor = random.randint(-100, 100)
        
        total_performance = base_performance + stats_bonus + random_factor
        
        return total_performance

    @classmethod
    def determine_position(cls, performance: float, race_class: Dict[str, Any]) -> int:
        """性能と레이스클래스に基づいて着順を決定"""
        # レースの格による勝ちやすさ調整
        grade_bonus = 0
        if race_class['grade'] == 'maiden':  # 新馬戦・未勝利戦
            grade_bonus = 100  # 勝ちやすい
        elif race_class['grade'] == 'allowance':  # 条件戦
            grade_bonus = 50
        elif race_class['grade'] == 'open':  # オープン
            grade_bonus = 0
        elif race_class['grade'] == 'graded':  # 重賞
            grade_bonus = -50  # 勝ちにくい
        
        adjusted_performance = performance + grade_bonus
        
        # レースの格による勝利閾値の設定（総合値ベース）
        win_thresholds = {
            'maiden': 300,    # 新馬戦・未勝利戦：総合値6程度で勝利可能
            'allowance': 500,  # 条件戦：総合値10程度
            'open': 750,      # オープン：総合値15程度で勝利可能
            'graded': 1000    # G3：総合値20程度、G2：総合値25程度、G1：総合値30程度で勝負
        }
        
        win_threshold = win_thresholds.get(race_class['grade'], 750)
        
        # 重賞クラス内での個別調整
        if race_class['grade'] == 'graded':
            if race_class['name'] == 'G3':
                win_threshold = 1000  # 総合値20で勝利可能
            elif race_class['name'] == 'G2':
                win_threshold = 1250  # 総合値25で勝利可能
            elif race_class['name'] == 'G1':
                win_threshold = 1500  # 総合値30で勝負
        
        # 順位決定（레이스클래스に応じた閾値を使用）
        if adjusted_performance > win_threshold:
            position = 1
        elif adjusted_performance > win_threshold - 100:
            position = 2
        elif adjusted_performance > win_threshold - 200:
            position = 3
        elif adjusted_performance > win_threshold - 300:
            position = random.randint(4, 6)
        else:
            position = random.randint(7, 12)
        
        return position

    @classmethod
    def calculate_prize_money(cls, position: int, race_class: Dict[str, Any]) -> int:
        """着順と賞金額を計算"""
        if 1 <= position <= len(race_class['base_prize']):
            return race_class['base_prize'][position - 1]
        return 0


class RaceResultProcessor:
    """レース結果の処理を管理"""
    
    @classmethod
    def update_horse_stats(cls, horse: Dict[str, Any], position: int, race_class: Dict[str, Any]) -> None:
        """レース結果に基づいて馬の能力を更新"""
        # レース回数を増加
        horse['races'] += 1
        
        # 勝利時の処理
        if position == 1:
            horse['wins'] += 1
            
            # グレード勝利記録を更新
            if race_class['name'] == 'G3':
                horse['g3_wins'] = horse.get('g3_wins', 0) + 1
            elif race_class['name'] == 'G2':
                horse['g2_wins'] = horse.get('g2_wins', 0) + 1

    @classmethod
    def generate_promotion_message(cls, horse: Dict[str, Any], race_class: Dict[str, Any], position: int) -> Optional[str]:
        """クラス昇格メッセージを生成"""
        if position != 1:
            return None
            
        new_wins = horse['wins']
        
        # G1勝利時の特別メッセージ
        if race_class['name'] == 'G1':
            return 'G1勝利！最高峰を制覇しました！'
        
        # G3・G2勝利時の特別メッセージ（最優先）
        elif race_class['name'] == 'G3':
            return 'G3勝利！G2レースに参戦可能になりました！'
        elif race_class['name'] == 'G2':
            return 'G2勝利！G1レースに参戦可能になりました！'
        
        # 通常の勝利数による昇格メッセージ
        elif new_wins == 1:
            return '1勝クラスに昇格しました！'
        elif new_wins == 2:
            return '2勝クラスに昇格しました！'
        elif new_wins == 3:
            return '3勝クラスに昇格しました！'
        elif new_wins == 4:
            return 'オープンクラスに昇格しました！'
        elif new_wins >= 5 and race_class['name'] == 'OP':
            return 'OPを勝利しました'
        elif new_wins == 5:
            return 'G3レースに参戦可能になりました！'
        
        # 条件不足の場合
        elif new_wins == 6 and horse.get('g3_wins', 0) == 0:
            return '6勝達成！（G2出走にはG3勝利が必要）'
        elif new_wins == 7 and horse.get('g2_wins', 0) == 0:
            return '7勝達成！（G1出走にはG2勝利が必要）'
        
        return None

    @classmethod
    def create_race_result(cls, game_data: Dict[str, Any], race_class: Dict[str, Any], 
                          position: int, prize: int, performance: float, 
                          promotion_message: Optional[str], g1_reward_message: Optional[str]) -> Dict[str, Any]:
        """レース結果オブジェクトを作成"""
        return {
            'day': game_data['day'],
            'race_class': race_class['name'],
            'position': position,
            'prize': prize,
            'performance': round(performance, 1),
            'promotion': promotion_message,
            'g1_reward': g1_reward_message
        }


class RaceSystem:
    """レースシステム全体を管理するメインクラス"""
    
    @classmethod
    def validate_race_entry(cls, horse: Dict[str, Any], race_name: str) -> Tuple[bool, Optional[str]]:
        """レース出走の事前チェック"""
        # レース回数制限チェック
        if horse['races'] >= horse['max_races']:
            return False, f'この馬は既に{horse["max_races"]}回出走済みです。'
        
        # レースクラス存在チェック
        race_class = RaceClass.get_race_by_name(race_name)
        if not race_class:
            return False, '指定されたレースクラスが見つかりません。'
        
        # 出走資格チェック
        if not RaceClass.can_enter_race(horse, race_class):
            return False, f'{race_class["name"]}には出走資格がありません。'
        
        return True, None

    @classmethod
    def run_race(cls, horse: Dict[str, Any], race_name: str) -> Tuple[int, float, int]:
        """レースを実行し、着順・性能・賞金を返す"""
        race_class = RaceClass.get_race_by_name(race_name)
        
        # レースシミュレーション
        performance = RaceSimulator.calculate_performance(horse)
        position = RaceSimulator.determine_position(performance, race_class)
        prize = RaceSimulator.calculate_prize_money(position, race_class)
        
        return position, performance, prize

    @classmethod
    def run_race_with_distance(cls, horse: Dict[str, Any], race_class: Dict[str, Any], 
                              distance: int, distance_factor: float) -> Tuple[int, float, List[int]]:
        """距離を考慮したレースを実行"""
        # 距離補正を適用した性能計算
        base_performance = RaceSimulator.calculate_performance(horse)
        adjusted_performance = base_performance * distance_factor
        
        # 距離による追加補正
        if distance <= 1200:  # スプリント
            # 短距離はスピード重視、ランダム性高め
            adjusted_performance *= (0.9 + random.random() * 0.3)
        elif distance >= 2800:  # 長距離
            # 長距離はスタミナ重視、安定性重視
            adjusted_performance *= (0.95 + random.random() * 0.15)
        else:
            # 中距離は標準
            adjusted_performance *= (0.95 + random.random() * 0.2)
        
        position = RaceSimulator.determine_position(adjusted_performance, race_class)
        
        return position, adjusted_performance, race_class['base_prize']

    @classmethod
    def process_race_result(cls, game_data: Dict[str, Any], horse: Dict[str, Any], 
                           race_name: str, position: int, performance: float, prize: int,
                           g1_reward_processor=None) -> Dict[str, Any]:
        """レース結果を処理してレスポンスを作成"""
        race_class = RaceClass.get_race_by_name(race_name)
        
        # 馬の能力更新
        RaceResultProcessor.update_horse_stats(horse, position, race_class)
        
        # 昇格メッセージ生成
        promotion_message = RaceResultProcessor.generate_promotion_message(horse, race_class, position)
        
        # G1勝利時の特別報酬処理
        g1_reward_message = None
        if position == 1 and race_class['name'] == 'G1' and g1_reward_processor:
            g1_reward_message = g1_reward_processor(game_data)
        
        # レース結果を記録
        race_result = RaceResultProcessor.create_race_result(
            game_data, race_class, position, prize, performance, 
            promotion_message, g1_reward_message
        )
        game_data['race_history'].append(race_result)
        
        return {
            'success': True,
            'result': race_result,
            'horse': horse,
            'day': game_data['day']
        }