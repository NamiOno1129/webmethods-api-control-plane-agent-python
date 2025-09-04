"""
HULFT Gateway Mock Server を使用した統合テスト
"""

import asyncio
import aiohttp
import sys
import os
from datetime import datetime

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from src.webmethods_agent.connectors.hulft_gateway import HULFTGatewayConnector

async def test_mock_integration():
    '''Mock Server統合テスト'''
    print('🧪 HULFT Mock Server 統合テスト開始')
    print('=' * 40)
    
    mock_url = 'http://localhost:8443'
    
    # 1. Mock Server 接続テスト
    print('\\n1. Mock Server 接続テスト...')
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f'{mock_url}/api/v1/health') as response:
                if response.status == 200:
                    data = await response.json()
                    print(f'✅ サーバー状態: {data.get("status", "Unknown")}')
                else:
                    print(f'❌ 接続失敗: {response.status}')
                    return False
    except Exception as e:
        print(f'❌ 接続エラー: {e}')
        return False
    
    # 2. Connector テスト
    print('\\n2. HULFT Connector テスト...')
    connector_config = {
        'gateway_url': mock_url,
        'runtime_name': 'integration-test',
        'admin_username': 'admin',
        'admin_password': 'admin123',
        'verify_ssl': False
    }
    
    try:
        async with HULFTGatewayConnector(**connector_config) as connector:
            # ヘルスチェック
            health = await connector.get_health_status()
            print(f'✅ ヘルスチェック: {health["status"]}')
            
            # API取得
            apis = await connector.get_apis()
            print(f'✅ API数: {len(apis)}')
            
            # メトリクス取得
            metrics = await connector.get_metrics()
            print(f'✅ メトリクス数: {len(metrics)}')
            
            # トラフィック分析
            analytics = await connector.get_traffic_analytics()
            print(f'✅ 分析データ: {analytics.get("total_requests", "N/A")} requests')
            
            return True
            
    except Exception as e:
        print(f'❌ Connector エラー: {e}')
        return False

if __name__ == '__main__':
    print(f'テスト開始時刻: {datetime.now()}')
    
    success = asyncio.run(test_mock_integration())
    
    if success:
        print('\\n🎉 すべてのテストが成功しました!')
    else:
        print('\\n❌ テストに失敗しました')
        sys.exit(1)
