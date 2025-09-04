# HULFT API Gateway との統合ガイド

webMethods API Control Plane Agent と HULFT API Gateway の統合方法について説明します。

## 🎯 概要

HULFT API Gateway は企業間データ連携に特化したAPIゲートウェイです。このコネクタにより、以下の監視データをwebMethods API Control Planeに送信できます：

- **ヘルスステータス**: Gateway の稼働状況
- **API情報**: 登録されているAPIの一覧と詳細
- **パフォーマンスメトリクス**: リクエスト数、レスポンス時間、エラー率
- **トラフィック分析**: クライアント情報、ピーク時間帯の分析

## 🚀 クイックスタート

### 1. 設定ファイルの準備

`ash
# 設定ファイルをコピー
copy config\\hulft_gateway.env.example config\\hulft_gateway.env

# 設定ファイルを編集
notepad config\\hulft_gateway.env


Write-Host "md"
# ファイルの終端部分を追加
@"

Write-Host "md" 
Write-Host "✅ HULFT Gateway統合ガイドが作成されました！" -ForegroundColor Green
Write-Host "📁 ファイル場所: docs\HULFT_GATEWAY_INTEGRATION.md" -ForegroundColor Cyan
