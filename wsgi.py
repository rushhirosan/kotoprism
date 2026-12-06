from app import create_app

app = create_app()  # 設定は環境変数のみ（.env.example 参照）。キー未設定なら起動時に失敗する
