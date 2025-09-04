"""
HULFT API Gateway との統合例
webMethods API Control Plane Agent での HULFT Gateway 監視設定
"""

import asyncio
import os
import sys
from datetime import datetime

# パスを追加してモジュールをインポート
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from src.webmethods_agent.enhanced_agent import EnhancedWebMethodsAgent, AgentConfig
from src.webmethods_agent.connectors.hulft_gateway import HULFTGatewayConnector

class HULFTGatewayRuntimeConnector:
    """HULFT Gateway専用のランタイムコネクタ"""
    
    def __init__(self, gateway_url: str, runtime_name: str, 
                 admin_username: str = "admin", admin_password: str = "admin"):
        self.gateway_url = gateway_url
        self.runtime_name = runtime_name
        self.admin_username = admin_username
        self.admin_password = admin_password
        
    async def get_health_status(self):
        """HULFT Gateway のヘルスステータスを取得"""
        async with HULFTGatewayConnector(
            gateway_url=self.gateway_url,
            runtime_name=self.runtime_name,
            admin_username=self.admin_username,
            admin_password=self.admin_password,
            verify_ssl=False  # 開発環境では無効化
        ) as connector:
            return await connector.get_health_status()
    
    async def get_apis(self):
        """HULFT Gateway からAPI情報を取得"""
        async with HULFTGatewayConnector(
            gateway_url=self.gateway_url,
            runtime_name=self.runtime_name,
            admin_username=self.admin_username,
            admin_password=self.admin_password,
            verify_ssl=False
        ) as connector:
            return await connector.get_apis()
    
    async def get_metrics(self):
        """HULFT Gateway からメトリクスを取得"""
        async with HULFTGatewayConnector(
            gateway_url=self.gateway_url,
            runtime_name=self.runtime_name,
            admin_username=self.admin_username,
            admin_password=self.admin_password,
            verify_ssl=False
        ) as connector:
            return await connector.get_metrics()

async def main():
    """HULFT Gateway Agent のメイン実行関数"""
    
    print("HULFT API Gateway - webMethods Control Plane Agent")
    print("=" * 55)
    print(f"開始時刻: {datetime.now()}")
    print()
    
    # HULFT Gateway 設定
    hulft_config = {
        'gateway_url': os.getenv('HULFT_GATEWAY_URL', 'https://localhost:8443'),
        'runtime_name': os.getenv('RUNTIME_NAME', 'HULFT-API-Gateway'),
        'admin_username': os.getenv('HULFT_ADMIN_USERNAME', 'admin'),
        'admin_password': os.getenv('HULFT_ADMIN_PASSWORD', 'admin')
    }
    
    print("HULFT Gateway 設定:")
    print(f"  URL: {hulft_config['gateway_url']}")
    print(f"  Runtime Name: {hulft_config['runtime_name']}")
    print(f"  Username: {hulft_config['admin_username']}")
    print()
    
    # webMethods API Control Plane 設定
    control_plane_config = AgentConfig(
        control_plane_url=os.getenv('CONTROL_PLANE_URL', 'https://localhost:8080'),
        username=os.getenv('CONTROL_PLANE_USERNAME', 'Administrator'),
        password=os.getenv('CONTROL_PLANE_PASSWORD', 'manage'),
        tenant_id=os.getenv('CONTROL_PLANE_TENANT_ID'),
        runtime_name=hulft_config['runtime_name'],
        runtime_type='HULFT_API_GATEWAY',
        runtime_description='HULFT API Gateway Runtime for Enterprise Integration',
        runtime_url=hulft_config['gateway_url'],
        heartbeat_interval=int(os.getenv('HEARTBEAT_INTERVAL', '30')),
        asset_sync_interval=int(os.getenv('ASSET_SYNC_INTERVAL', '300')),
        metrics_sync_interval=int(os.getenv('METRICS_SYNC_INTERVAL', '60')),
        verify_ssl=False  # 開発環境
    )
    
    print("webMethods Control Plane 設定:")
    print(f"  URL: {control_plane_config.control_plane_url}")
    print(f"  Username: {control_plane_config.username}")
    print(f"  Runtime Type: {control_plane_config.runtime_type}")
    print()
    
    # HULFT Gateway コネクタ作成
    hulft_connector = HULFTGatewayRuntimeConnector(**hulft_config)
    
    # 接続テスト
    print("接続テスト実行中...")
    try:
        # ヘルスチェックテスト
        health_status = await hulft_connector.get_health_status()
        print(f"✅ HULFT Gateway ヘルスチェック: {health_status['status']}")
        
        # API情報テスト
        apis = await hulft_connector.get_apis()
        print(f"✅ API情報取得: {len(apis)} 個のAPI")
        
        # メトリクステスト
        metrics = await hulft_connector.get_metrics()
        print(f"✅ メトリクス取得: {len(metrics)} 個のメトリクス")
        
        print()
        
    except Exception as e:
        print(f"❌ 接続テスト失敗: {e}")
        print("HULFT Gateway の設定を確認してください")
        return
    
    # Enhanced Agent 作成・起動
    print("webMethods Agent 起動中...")
    
    # ヘルスチェックポート設定
    health_port = int(os.getenv('HEALTH_CHECK_PORT', '8080'))
    
    agent = EnhancedWebMethodsAgent(control_plane_config, health_port)
    
    # カスタムランタイムコネクタを設定
    agent.runtime_connector = hulft_connector
    
    try:
        print()
        print("🚀 Agent 起動完了！")
        print(f"   Health Check: http://localhost:{health_port}/health")
        print(f"   Metrics: http://localhost:{health_port}/metrics") 
        print(f"   Status: http://localhost:{health_port}/status")
        print()
        print("停止するには Ctrl+C を押してください")
        print("-" * 55)
        
        await agent.start()
        
    except KeyboardInterrupt:
        print("\\n👋 ユーザーによって停止されました")
    except Exception as e:
        print(f"\\n❌ Agent エラー: {e}")
    finally:
        try:
            await agent.shutdown()
        except:
            pass

if __name__ == "__main__":
    # Windows環境対応
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    
    # メイン実行
    asyncio.run(main())
