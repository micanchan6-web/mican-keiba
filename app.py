from flask import Flask, render_template, request, jsonify
import secrets
from rewards import G1RewardSystem
from race_system import RaceSystem, RaceClass
from breeding_system import BreedingSystem, BreedingHorseManager
from horse_production import HorseProductionSystem, NameGenerator, HiddenParameters

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)

# グローバルゲームデータ（簡易的な保存）
game_sessions = {}

def _update_item_times(game_data):
    """アイテムの残り時間をリアルタイムで更新"""
    import time
    current_time = time.time()
    items = game_data.get('items', [])
    for item in items:
        if item.get('active', False):
            start_time = item.get('start_time', current_time)
            duration_seconds = item.get('duration', 3) * 3600  # 時間を秒に変換
            elapsed_time = current_time - start_time
            remaining_time = max(0, duration_seconds - elapsed_time)
            
            if remaining_time > 0:
                item['remaining_minutes'] = int(remaining_time / 60)  # 秒を分に変換
            else:
                item['active'] = False
                item['remaining_minutes'] = 0
                item['start_time'] = 0

def get_or_create_session(client_session_id):
    """セッション取得または作成"""
    # セッションIDが無効な場合は新規作成
    if not client_session_id:
        client_session_id = secrets.token_hex(8)
        game_sessions[client_session_id] = init_game()
    elif client_session_id not in game_sessions:
        # セッションIDはあるがデータが消えている場合は新規作成
        game_sessions[client_session_id] = init_game()
    
    # 既存セッションにitemsフィールドがない場合は追加
    game_data = game_sessions[client_session_id]
    if 'items' not in game_data:
        game_data['items'] = []
    if 'cash' not in game_data:
        game_data['cash'] = 1000000  # 初期所持金
    
    return client_session_id, game_data

# ゲームの初期化
def init_game():
    # テスト用の初期繁殖馬を作成
    
    # テスト用種牡馬
    test_stallion = {
        'name': 'テストスタリオン',
        'gender': '牡',
        'age': 0,
        'stats': {'スピード': 75, 'スタミナ': 75, 'コーナー': 75, '馬群突破': 75, '勝負根性': 75, '瞬発力': 75},
        'overall': 10.0,
        'initial_overall': 10.0,
        'final_overall': 10.0,
        'wins': 10,
        'races': 0,
        'breeding_count': 5,
        'retired_day': 1,
        # 隠しパラメータ
        'rarity': 'R',
        'origin': 'initial',
        'hidden_params': HiddenParameters.get_display_info({
            'rarity': 'R', 
            'origin': 'initial'
        })
    }
    
    # テスト用繁殖牝馬
    test_mare = {
        'name': 'テストブルードメア',
        'gender': '牝',
        'age': 0,
        'stats': {'スピード': 75, 'スタミナ': 75, 'コーナー': 75, '馬群突破': 75, '勝負根性': 75, '瞬発力': 75},
        'overall': 10.0,
        'initial_overall': 10.0,
        'final_overall': 10.0,
        'wins': 10,
        'races': 0,
        'breeding_count': 5,
        'retired_day': 1,
        # 隠しパラメータ
        'rarity': 'R',
        'origin': 'initial',
        'hidden_params': HiddenParameters.get_display_info({
            'rarity': 'R', 
            'origin': 'initial'
        })
    }
    
    return {
        'day': 1,
        'cash': 1000000,  # 初期所持金
        'horse': None,  # 初期状態では馬なし
        'stallions': [test_stallion],  # テスト用種牡馬を追加
        'broodmares': [test_mare],  # テスト用繁殖牝馬を追加
        'items': [  # 初期アイテムとして調教カードを追加
            {
                'name': '3時間調教完璧カード',
                'type': 'training_partner',
                'duration': 3,
                'description': '調教が必ず「完璧」になる',
                'effect': '完璧な調教効果',
                'count': 3,  # 初期所持数
                'active': False,
                'remaining_minutes': 0,
                'start_time': 0
            }
        ],
        'training_history': [],
        'race_history': []
    }

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/horse', methods=['GET'])
def get_horse():
    client_session_id = request.args.get('session_id')
    
    # セッション確認・作成
    client_session_id, game_data = get_or_create_session(client_session_id)
    
    response_data = game_data.copy()

    # 繁殖馬情報を整理（残り生産回数を追加）
    for stallion in response_data['stallions']:
        stallion['remaining_breedings'] = stallion.get('breeding_count', 0)
    for mare in response_data['broodmares']:
        mare['remaining_breedings'] = mare.get('breeding_count', 0)
    
    return jsonify({
        'session_id': client_session_id,
        **response_data
    })

@app.route('/api/buy_horse', methods=['POST'])
def buy_horse():
    data = request.get_json()
    client_session_id = data.get('session_id')
    horse_name = data.get('name', '').strip()
    horse_type = data.get('horse_type', 'バランス')
    gender = data.get('gender')
    
    # セッションIDが無効な場合のみ新規作成
    if not client_session_id:
        client_session_id = secrets.token_hex(8)
        game_sessions[client_session_id] = init_game()
    elif client_session_id not in game_sessions:
        game_sessions[client_session_id] = init_game()
    
    game_data = game_sessions[client_session_id]
    
    # 馬名が空の場合は冠名設定を考慮して自動生成
    if not horse_name:
        prefix = data.get('prefix', '')
        position = data.get('position', 'first')
        
        if prefix:
            horse_name = NameGenerator.generate_name_with_prefix(prefix, position)
        else:
            horse_name = NameGenerator.generate_random_name()
    
    # 新しい馬生産システムを使用
    result = HorseProductionSystem.purchase_horse(game_data, horse_name, horse_type, gender)
    
    if not result['success']:
        return jsonify({'error': result['message']}), 400
    
    return jsonify({
        'message': result['message'],
        'game_data': game_data,
        'session_id': client_session_id
    })

@app.route('/api/train', methods=['POST'])
def train():
    data = request.get_json()
    training_type = data.get('type')
    client_session_id = data.get('session_id')
    
    # セッション確認・作成
    client_session_id, game_data = get_or_create_session(client_session_id)
    
    # アイテム時間をリアルタイムで更新
    _update_item_times(game_data)
    
    # 新しい調教システムを使用
    result = HorseProductionSystem.execute_training(game_data, training_type)
    
    if not result['success']:
        return jsonify({'error': result['message']}), 400
    
    return jsonify({
        'success': True,
        'horse': result['horse'],
        'day': result['day'],
        'training_result': result.get('result', {}),
        'message': result.get('message', ''),
        'session_id': client_session_id
    })

@app.route('/api/available_races', methods=['GET'])
def get_available_races():
    client_session_id = request.args.get('session_id')
    
    if not client_session_id or client_session_id not in game_sessions:
        return jsonify({'error': 'セッションが無効です。'}), 400
    
    game_data = game_sessions[client_session_id]
    horse = game_data['horse']
    
    if horse is None:
        return jsonify({'error': '馬を購入してください。'}), 400

    # 新しいレースシステムを使用
    available_races = RaceClass.get_available_races(horse)
    
    return jsonify({
        'available_races': available_races,
        'session_id': client_session_id,
        'debug': {
            'total_wins': horse.get('wins', 0),
            'total_races': horse.get('races', 0),
            'available_count': len(available_races)
        }
    })

@app.route('/api/race', methods=['POST'])
def race():
    data = request.get_json()
    client_session_id = data.get('session_id')
    selected_race = data.get('race_class')
    
    if not client_session_id or client_session_id not in game_sessions:
        client_session_id = secrets.token_hex(8)
        game_sessions[client_session_id] = init_game()
    
    game_data = game_sessions[client_session_id]
    horse = game_data['horse']
    
    # 馬を所持しているかチェック
    if horse is None:
        return jsonify({'error': '馬を購入してください。'}), 400
    
    # 新しいレースシステムを使用して事前検証
    is_valid, error_message = RaceSystem.validate_race_entry(horse, selected_race)
    if not is_valid:
        return jsonify({'error': error_message}), 400
    
    # レース実行
    position, performance, prize = RaceSystem.run_race(horse, selected_race)
    
    # レース後処理
    game_data['day'] += 1
    horse['age'] += 1
    horse['can_train'] = True  # 調教フラグをリセット
    
    # G1勝利報酬処理用の関数を定義
    def g1_reward_processor(game_data):
        return G1RewardSystem.process_g1_reward(game_data)
    
    # レース結果処理
    result = RaceSystem.process_race_result(
        game_data, horse, selected_race, position, performance, prize, g1_reward_processor
    )
    
    return jsonify(result)

@app.route('/api/enter_race', methods=['POST'])
def enter_race():
    """距離選択対応のレース出走API"""
    data = request.get_json()
    print('[enter_race] request data:', data)
    client_session_id = data.get('session_id')
    race_name = data.get('race_name')
    distance = data.get('distance', 1600)  # デフォルトは1600m
    try:
        if not client_session_id or client_session_id not in game_sessions:
            client_session_id = secrets.token_hex(8)
            game_sessions[client_session_id] = init_game()

        game_data = game_sessions[client_session_id]
        horse = game_data['horse']

        # 馬を所持しているかチェック
        if horse is None:
            return jsonify({'success': False, 'message': '馬を購入してください。'}), 400

        # レース条件を確認
        available_races = RaceClass.get_available_races(horse)
        selected_race = None

        for race in available_races:
            if race['name'] == race_name:
                selected_race = race
                break

        if not selected_race:
            return jsonify({'success': False, 'message': 'このレースには出走できません。'}), 400

        # 距離による能力補正を計算
        distance_factor = calculate_distance_factor(horse, distance)

        # レース実行（距離を考慮）
        position, performance, base_prize = RaceSystem.run_race_with_distance(horse, selected_race, distance, distance_factor)

        # 賞金計算
        prize = base_prize[position - 1] if position <= len(base_prize) else 0

        # レース後処理
        game_data['day'] += 1
        horse['age'] += 1
        horse['can_train'] = True
        horse['races'] = horse.get('races', 0) + 1

        # レース履歴に追加
        race_record = {
            'day': game_data['day'],
            'race_name': race_name,
            'distance': f"{distance}m",
            'position': position,
            'performance': performance,
            'prize': prize
        }

        if 'race_history' not in horse:
            horse['race_history'] = []
        horse['race_history'].append(race_record)

        # 賞金を追加
        game_data['cash'] += prize

        # 結果メッセージ
        position_text = ['1着', '2着', '3着', '4着', '5着'][min(position - 1, 4)]
        message = f"{race_name}（{distance}m）で{position_text}！賞金{prize:,}円を獲得しました。"

        response_payload = {
            'success': True,
            'message': message,
            'game_data': game_data,
            'race_result': {
                'position': position,
                'performance': performance,
                'prize': prize,
                'distance': distance
            }
        }
        # 追加ログ: サーバーがクライアントに返すレスポンスを出力
        try:
            print('[enter_race] response payload:', response_payload)
        except Exception:
            # print が失敗しても処理を継続
            pass

        return jsonify(response_payload)
    except Exception as e:
        import traceback
        traceback.print_exc()
        print('[enter_race] Exception:', e)
        return jsonify({'success': False, 'message': 'サーバーでエラーが発生しました。'}), 500

def calculate_distance_factor(horse, distance):
    """距離による能力補正を計算"""
    # 基準距離を1600mとして、距離による補正を計算
    base_distance = 1600
    
    # 馬の能力値を取得（日本語キー対応）
    speed = horse['stats'].get('スピード', 50)
    stamina = horse['stats'].get('スタミナ', 50)
    
    if distance <= 1200:  # スプリント
        # スピード重視
        return 0.9 + (speed / 100) * 0.2
    elif distance <= 1600:  # マイル
        # バランス型
        return 1.0
    elif distance <= 2400:  # 中距離
        # スタミナやや重視
        return 0.95 + (stamina / 100) * 0.1
    else:  # 長距離
        # スタミナ重視
        return 0.9 + (stamina / 100) * 0.2

@app.route('/api/retire_horse', methods=['POST'])
def retire_horse():
    data = request.get_json()
    client_session_id = data.get('session_id')
    
    if not client_session_id or client_session_id not in game_sessions:
        return jsonify({'error': 'セッションが無効です。'}), 400
    
    game_data = game_sessions[client_session_id]
    horse = game_data['horse']
    
    if horse is None:
        return jsonify({'error': '馬がいません。'}), 400
    
    # 新しい繁殖馬管理システムを使用して引退処理
    message = BreedingHorseManager.add_breeding_horse(game_data, horse.copy())
    
    # 現役馬をクリア
    game_data['horse'] = None
    
    return jsonify({
        'message': message,
        'game_data': game_data,
        'session_id': client_session_id
    })

@app.route('/api/breed', methods=['POST'])
def breed():
    data = request.get_json()
    client_session_id = data.get('session_id')
    stallion_name = data.get('stallion')
    mare_name = data.get('mare')
    foal_name = data.get('name', '').strip()
    
    # 馬名が空の場合は冠名設定を考慮して自動生成
    if not foal_name:
        prefix = data.get('prefix', '')
        position = data.get('position', 'first')
        
        if prefix:
            foal_name = NameGenerator.generate_name_with_prefix(prefix, position)
        else:
            foal_name = NameGenerator.generate_random_name()
    
    if not client_session_id or client_session_id not in game_sessions:
        return jsonify({'error': 'セッションが無効です。'}), 400
    
    game_data = game_sessions[client_session_id]
    
    # すでに現役馬がいる場合
    if game_data['horse'] is not None:
        return jsonify({'error': '既に現役馬がいます。引退させてから繁殖してください。'}), 400
    
    # 新しい繁殖システムを使用して繁殖実行
    result = BreedingSystem.execute_breeding(
        game_data, stallion_name, mare_name, foal_name, NameGenerator.generate_random_name
    )
    
    if not result['success']:
        return jsonify({'error': result['message']}), 400
    
    # 仔馬をゲームデータに設定
    foal = result['foal']
    foal.update({
        'price': 0,
        'can_train': True,
        'retired': False,
        'race_class': '新馬戦',
        'g3_wins': 0,
        'g2_wins': 0,
        'parents': {
            'stallion': stallion_name,
            'mare': mare_name
        }
    })
    game_data['horse'] = foal
    
    # 生産回数が0になった馬をリストから除去
    game_data['stallions'] = [s for s in game_data['stallions'] if s.get('breeding_count', s.get('remaining_breedings', 0)) > 0]
    game_data['broodmares'] = [m for m in game_data['broodmares'] if m.get('breeding_count', m.get('remaining_breedings', 0)) > 0]
    
    gender_str = '牡馬' if foal['gender'] == '牡' else '牝馬'
    message = f"{stallion_name} × {mare_name} の仔馬({gender_str})が誕生しました！"
    
    return jsonify({
        'message': message,
        'game_data': game_data,
        'session_id': client_session_id
    })

@app.route('/api/reset', methods=['POST'])
def reset_game():
    data = request.get_json() or {}
    old_session_id = data.get('session_id')
    
    # 古いセッションを削除
    if old_session_id and old_session_id in game_sessions:
        del game_sessions[old_session_id]
        print(f"[DEBUG] Deleted session: {old_session_id}")
    
    # 新しいセッションIDを発行
    new_session_id = secrets.token_hex(8)
    game_sessions[new_session_id] = init_game()
    
    print(f"[DEBUG] Created new session: {new_session_id}")
    print(f"[DEBUG] Active sessions: {list(game_sessions.keys())}")
    
    return jsonify({
        'message': 'ゲームをリセットしました',
        'game_data': game_sessions[new_session_id],
        'session_id': new_session_id
    })

@app.route('/api/delete_breeder', methods=['POST'])
def delete_breeder():
    data = request.get_json()
    client_session_id = data.get('session_id')
    horse_name = data.get('name')
    horse_type = data.get('type')  # 'stallion' or 'mare'
    
    if not client_session_id or client_session_id not in game_sessions:
        return jsonify({'error': 'セッションが無効です。'}), 400
    
    game_data = game_sessions[client_session_id]
    
    # 新しい繁殖馬管理システムを使用
    success, message = BreedingHorseManager.delete_breeding_horse(game_data, horse_name, horse_type)
    
    if not success:
        return jsonify({'error': message}), 400
    
    return jsonify({
        'message': message,
        'session_id': client_session_id
    })

@app.route('/api/items', methods=['GET'])
def get_items():
    """アイテム一覧を取得"""
    try:
        session_id = request.args.get('session_id')
        if not session_id:
            return jsonify({'error': 'Session ID required'}), 400
        
        # セッション確認・作成
        client_session_id, game_data = get_or_create_session(session_id)
        
        # アイテム時間をリアルタイムで更新
        _update_item_times(game_data)
        
        return jsonify({
            'items': game_data.get('items', []),
            'session_id': client_session_id
        })
    except Exception as e:
        print(f"Error getting items: {e}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/use_item', methods=['POST'])
def use_item():
    """アイテムを使用"""
    try:
        data = request.json
        session_id = data.get('session_id')
        item_id = data.get('item_id', 0)
        
        if not session_id:
            return jsonify({'error': 'Session ID required'}), 400
        
        # セッション確認・作成
        client_session_id, game_data = get_or_create_session(session_id)
        
        # アイテム存在確認
        items = game_data.get('items', [])
        if item_id >= len(items):
            return jsonify({'error': '指定されたアイテムが見つかりません'}), 400
        
        item = items[item_id]
        
        # アイテムの使用可能チェック
        if item.get('count', 0) <= 0:
            return jsonify({'error': 'アイテムの所持数が不足しています'}), 400
        
        if item.get('active', False):
            return jsonify({'error': 'このアイテムは既に使用中です'}), 400
        
        # アイテムを使用（アクティブ化）
        import time
        item['active'] = True
        item['start_time'] = time.time()  # リアルタイムで開始時刻を記録
        item['remaining_minutes'] = item.get('duration', 3) * 60  # 時間を分に変換
        item['count'] -= 1
        
        # カウントが0になったらアイテムを削除
        if item['count'] <= 0:
            items.pop(item_id)
        
        return jsonify({
            'message': f'{item.get("name", "アイテム")}を使用しました（{item.get("duration", 3)}時間効果）',
            'success': True,
            'used_item': item,
            'items': items,  # フロントエンドが期待するフィールド名に統一
            'session_id': client_session_id
        })
    except Exception as e:
        print(f"Error using item: {e}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/generate_horse_name', methods=['GET'])
def generate_horse_name():
    """馬名自動生成API（冠名設定対応）"""
    # クエリパラメータから冠名設定を取得
    prefix = request.args.get('prefix', '')
    position = request.args.get('position', 'first')
    
    if prefix:
        # 冠名設定がある場合は冠名付き馬名を生成
        generated_name = NameGenerator.generate_name_with_prefix(prefix, position)
    else:
        # 冠名設定がない場合は通常の馬名を生成
        generated_name = NameGenerator.generate_random_name()
    
    return jsonify({'name': generated_name})

def graceful_shutdown():
    """適切な終了処理"""
    print("\n終了処理を実行中...")
    # ここで必要に応じてデータ保存などの処理を追加
    print("アプリケーションが正常に終了しました。")


@app.errorhandler(404)
def handle_404(error):
    """APIやページが見つからない場合はJSONで応答する（ブラウザの英語ページ防止）"""
    try:
        return jsonify({'error': '指定されたAPIまたはページが見つかりません。'}), 404
    except Exception:
        return ('指定されたAPIまたはページが見つかりません。', 404)


@app.errorhandler(500)
def handle_500(error):
    """内部サーバーエラー時にJSONで応答する（ブラウザの英語ページ防止）"""
    try:
        return jsonify({'error': 'サーバーでエラーが発生しました。'}), 500
    except Exception:
        return ('サーバーでエラーが発生しました。', 500)

if __name__ == '__main__':
    import signal
    import sys
    import atexit
    
    # シグナルハンドラーの設定
    def signal_handler(sig, frame):
        graceful_shutdown()
        sys.exit(0)
    
    # SIGINT (Ctrl+C) とSIGTERMのハンドリング
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # プログラム終了時の処理
    atexit.register(graceful_shutdown)
    
    try:
        print("サーバーを起動中...")
        app.run(debug=True, port=5002, threaded=True)
    except KeyboardInterrupt:
        graceful_shutdown()
