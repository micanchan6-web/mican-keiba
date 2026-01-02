## 配布形式について（HTML + Python のみ）

このリポジトリはユーザーの要望により、フロントエンドのスタイルとスクリプトをテンプレート内に移動し、配布物を「HTML と Python のみ」に整理しました。

- 削除されたファイル: `static/style.css`, `static/script.js`（内容はテンプレートに移動済み）
- 移動先テンプレート:
  - `templates/partials/_styles.html` — 元のCSSをここに配置
  - `templates/partials/_scripts.html` — 元のJavaScriptをここに配置

注意: 上記変更により `static/` に外部ファイルを配布する必要はなくなりました。テンプレート側でCSS/JSを読み込む構成になっています。

## 実行方法（簡易）

推奨: 仮想環境を作成して依存をインストールしてください。

```zsh
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 実行（次のいずれか）
# 1) 直接実行（`app.py` に `app.run(...)` が定義されている場合）
python app.py

# 2) Flask コマンドを使う（ポートを指定する場合）
export FLASK_APP=app.py
flask run --port 5002
```

ブラウザで以下にアクセスしてください（ポートは上記コマンドで指定したポートに合わせてください）:

```
http://localhost:5002
```

もし別の配布形式が必要であれば（例: 外部 `static/` に分離したい、ビルドツールを導入したい等）、お知らせください。
