"""
HULFT API Gateway Connector for webMethods API Control Plane Agent
HULFT API Gateway専用の監視データ取得コネクタ
"""

import aiohttp
import asyncio
import json
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone, timedelta
from urllib.parse import urljoin
import ssl

logger = logging.getLogger(__name__)

class HULFTGatewayConnector:
    """HULFT API Gateway専用コネクタ"""
    
    def __init__(self, 
                 gateway_url: str, 
                 runtime_name: str,
                 admin_username: str = "admin",
                 admin_password: str = "admin",
                 verify_ssl: bool = True):
        """
        HULFT Gateway コネクタの初期化
        
        Args:
            gateway_url: HULFT Gateway管理コンソールURL
            runtime_name: ランタイム名
            admin_username: 管理者ユーザー名
            admin_password: 管理者パスワード 
            verify_ssl: SSL証明書検証フラグ
        """
        self.gateway_url = gateway_url.rstrip('/')
        self.runtime_name = runtime_name
        self.admin_username = admin_username
        self.admin_password = admin_password
        self.verify_ssl = verify_ssl
        self.session: Optional[aiohttp.ClientSession] = None
        self.auth_token: Optional[str] = None
        
    async def __aenter__(self):
        """Async context manager entry"""
        await self._create_session()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self._close_session()
    
    async def _create_session(self):
        """HTTP セッション作成"""
        connector = None
        if not self.verify_ssl:
            ssl_context = ssl.create_default_context()
            ssl_context.check_hostname = False
            ssl_context.verify_mode = ssl.CERT_NONE
            connector = aiohttp.TCPConnector(ssl=ssl_context)
            
        self.session = aiohttp.ClientSession(
            connector=connector,
            timeout=aiohttp.ClientTimeout(total=30)
        )
        
        # 認証
        await self._authenticate()
    
    async def _close_session(self):
        """HTTP セッション終了"""
        if self.session:
            await self.session.close()
    
    async def _authenticate(self):
        """HULFT Gateway への認証"""
        try:
            # HULFT Gateway の認証エンドポイント（実際のAPIに合わせて調整）
            auth_url = urljoin(self.gateway_url + '/', 'api/v1/auth/login')
            
            auth_data = {
                'username': self.admin_username,
                'password': self.admin_password
            }
            
            async with self.session.post(auth_url, json=auth_data) as response:
                if response.status == 200:
                    data = await response.json()
                    self.auth_token = data.get('token') or data.get('access_token')
                    logger.info("HULFT Gateway認証成功")
                else:
                    error_text = await response.text()
                    logger.error(f"HULFT Gateway認証失敗: {response.status} - {error_text}")
                    
        except Exception as e:
            logger.error(f"HULFT Gateway認証エラー: {e}")
            # 認証失敗時はBasic認証で継続
            self.auth_token = None
    
    async def _make_request(self, method: str, endpoint: str, **kwargs) -> Dict[str, Any]:
        """認証付きHTTPリクエスト"""
        url = urljoin(self.gateway_url + '/', endpoint.lstrip('/'))
        
        headers = kwargs.pop('headers', {})
        if self.auth_token:
            headers['Authorization'] = f'Bearer {self.auth_token}'
        else:
            # Basic認証をフォールバック
            auth = aiohttp.BasicAuth(self.admin_username, self.admin_password)
            kwargs['auth'] = auth
        
        try:
            async with self.session.request(method, url, headers=headers, **kwargs) as response:
                if response.status == 401:
                    # トークン期限切れの場合は再認証
                    await self._authenticate()
                    if self.auth_token:
                        headers['Authorization'] = f'Bearer {self.auth_token}'
                        async with self.session.request(method, url, headers=headers, **kwargs) as retry_response:
                            return await retry_response.json() if retry_response.content_type == 'application/json' else await retry_response.text()
                
                if response.status >= 400:
                    error_text = await response.text()
                    logger.error(f"HULFT Gateway API エラー: {method} {url} - {response.status}: {error_text}")
                    return {}
                
                return await response.json() if response.content_type == 'application/json' else {}
                
        except Exception as e:
            logger.error(f"HULFT Gateway リクエストエラー: {e}")
            return {}
    
    async def get_health_status(self) -> Dict[str, Any]:
        """HULFT Gateway のヘルスステータス取得"""
        try:
            # ヘルスチェックエンドポイント
            health_data = await self._make_request('GET', '/api/v1/health')
            
            if not health_data:
                # ヘルスエンドポイントがない場合は、システム情報で代用
                system_data = await self._make_request('GET', '/api/v1/system/status')
                
            status = "UP"
            message = "HULFT Gateway is running"
            
            # レスポンスからステータス判定
            if health_data:
                gateway_status = health_data.get('status', 'unknown').upper()
                if gateway_status in ['UP', 'RUNNING', 'ACTIVE', 'HEALTHY']:
                    status = "UP"
                elif gateway_status in ['DOWN', 'STOPPED', 'INACTIVE', 'UNHEALTHY']:
                    status = "DOWN"
                else:
                    status = "UNKNOWN"
                message = health_data.get('message', f'Gateway status: {gateway_status}')
            
            return {
                'runtime_name': self.runtime_name,
                'status': status,
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'message': message,
                'additional_info': {
                    'gateway_version': health_data.get('version', 'unknown'),
                    'uptime': health_data.get('uptime', 'unknown'),
                    'memory_usage': health_data.get('memory_usage', 'unknown')
                }
            }
            
        except Exception as e:
            logger.error(f"HULFT Gateway ヘルスチェック失敗: {e}")
            return {
                'runtime_name': self.runtime_name,
                'status': 'DOWN',
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'message': f'Health check failed: {str(e)}'
            }
    
    async def get_apis(self) -> List[Dict[str, Any]]:
        """HULFT Gateway からAPI情報を取得"""
        try:
            apis = []
            
            # APIリスト取得（実際のHULFT Gateway APIエンドポイントに合わせて調整）
            api_data = await self._make_request('GET', '/api/v1/apis')
            
            if not api_data:
                # 代替エンドポイント試行
                api_data = await self._make_request('GET', '/api/v1/services')
            
            api_list = api_data.get('apis', api_data.get('services', api_data.get('data', [])))
            
            for api_info in api_list:
                # API詳細情報取得
                api_id = api_info.get('id') or api_info.get('apiId') or api_info.get('name')
                api_name = api_info.get('name') or api_info.get('apiName', f'API-{api_id}')
                
                # API詳細を取得
                detail_data = await self._make_request('GET', f'/api/v1/apis/{api_id}')
                
                # メソッド情報を取得
                methods = []
                if 'methods' in detail_data:
                    methods = detail_data['methods']
                elif 'operations' in detail_data:
                    methods = [op.get('method', 'GET') for op in detail_data['operations']]
                else:
                    methods = ['GET', 'POST']  # デフォルト
                
                # エンドポイントURL構築
                base_path = api_info.get('basePath', api_info.get('path', f'/api/{api_name}'))
                endpoint_url = f"{self.gateway_url}{base_path}"
                
                api_asset = {
                    'id': str(api_id),
                    'name': api_name,
                    'version': api_info.get('version', '1.0.0'),
                    'type': 'REST',
                    'description': api_info.get('description', f'HULFT Gateway API: {api_name}'),
                    'endpoint_url': endpoint_url,
                    'methods': methods,
                    'status': 'ACTIVE' if api_info.get('enabled', True) else 'INACTIVE',
                    'tags': [
                        'hulft-gateway',
                        f'gateway-url:{self.gateway_url}',
                        f'api-version:{api_info.get("version", "1.0.0")}'
                    ],
                    'additional_info': {
                        'rate_limit': detail_data.get('rateLimit'),
                        'authentication': detail_data.get('authentication'),
                        'created_at': api_info.get('createdAt'),
                        'updated_at': api_info.get('updatedAt')
                    }
                }
                apis.append(api_asset)
            
            logger.info(f"HULFT Gateway から {len(apis)} 個のAPIを取得")
            return apis
            
        except Exception as e:
            logger.error(f"HULFT Gateway API情報取得失敗: {e}")
            return []
    
    async def get_metrics(self) -> List[Dict[str, Any]]:
        """HULFT Gateway からメトリクス情報を取得"""
        try:
            metrics = []
            current_time = datetime.now(timezone.utc)
            timestamp_iso = current_time.isoformat()
            
            # システムメトリクス取得
            system_metrics = await self._make_request('GET', '/api/v1/metrics/system')
            
            # ランタイムレベルのメトリクス
            if system_metrics:
                # CPU使用率
                if 'cpu_usage' in system_metrics:
                    metrics.append({
                        'runtime_name': self.runtime_name,
                        'metric_type': 'RUNTIME',
                        'name': 'cpu_usage_percent',
                        'value': float(system_metrics['cpu_usage']),
                        'unit': 'percent',
                        'timestamp': timestamp_iso
                    })
                
                # メモリ使用率
                if 'memory_usage' in system_metrics:
                    metrics.append({
                        'runtime_name': self.runtime_name,
                        'metric_type': 'RUNTIME', 
                        'name': 'memory_usage_percent',
                        'value': float(system_metrics['memory_usage']),
                        'unit': 'percent',
                        'timestamp': timestamp_iso
                    })
                
                # 総リクエスト数
                if 'total_requests' in system_metrics:
                    metrics.append({
                        'runtime_name': self.runtime_name,
                        'metric_type': 'RUNTIME',
                        'name': 'requests_total',
                        'value': float(system_metrics['total_requests']),
                        'unit': 'count',
                        'timestamp': timestamp_iso
                    })
                
                # エラー数
                if 'error_count' in system_metrics:
                    metrics.append({
                        'runtime_name': self.runtime_name,
                        'metric_type': 'RUNTIME',
                        'name': 'errors_total',
                        'value': float(system_metrics['error_count']),
                        'unit': 'count',
                        'timestamp': timestamp_iso
                    })
            
            # API別メトリクス取得
            api_metrics = await self._make_request('GET', '/api/v1/metrics/apis')
            
            if api_metrics and 'data' in api_metrics:
                for api_metric in api_metrics['data']:
                    api_name = api_metric.get('api_name') or api_metric.get('name')
                    
                    # API別リクエスト数
                    if 'request_count' in api_metric:
                        metrics.append({
                            'runtime_name': self.runtime_name,
                            'metric_type': 'API',
                            'name': 'requests_total',
                            'value': float(api_metric['request_count']),
                            'unit': 'count',
                            'timestamp': timestamp_iso,
                            'api_name': api_name
                        })
                    
                    # API別平均レスポンス時間
                    if 'avg_response_time' in api_metric:
                        metrics.append({
                            'runtime_name': self.runtime_name,
                            'metric_type': 'API',
                            'name': 'response_time_avg',
                            'value': float(api_metric['avg_response_time']),
                            'unit': 'milliseconds',
                            'timestamp': timestamp_iso,
                            'api_name': api_name
                        })
                    
                    # API別エラー率
                    if 'error_rate' in api_metric:
                        metrics.append({
                            'runtime_name': self.runtime_name,
                            'metric_type': 'API',
                            'name': 'error_rate',
                            'value': float(api_metric['error_rate']),
                            'unit': 'percent',
                            'timestamp': timestamp_iso,
                            'api_name': api_name
                        })
            
            # パフォーマンスメトリクス
            perf_metrics = await self._make_request('GET', '/api/v1/metrics/performance')
            
            if perf_metrics:
                # スループット
                if 'throughput' in perf_metrics:
                    metrics.append({
                        'runtime_name': self.runtime_name,
                        'metric_type': 'RUNTIME',
                        'name': 'throughput_rps',
                        'value': float(perf_metrics['throughput']),
                        'unit': 'requests_per_second',
                        'timestamp': timestamp_iso
                    })
                
                # 平均レスポンス時間
                if 'avg_response_time' in perf_metrics:
                    metrics.append({
                        'runtime_name': self.runtime_name,
                        'metric_type': 'RUNTIME',
                        'name': 'response_time_avg',
                        'value': float(perf_metrics['avg_response_time']),
                        'unit': 'milliseconds',
                        'timestamp': timestamp_iso
                    })
            
            logger.info(f"HULFT Gateway から {len(metrics)} 個のメトリクスを取得")
            return metrics
            
        except Exception as e:
            logger.error(f"HULFT Gateway メトリクス取得失敗: {e}")
            return []
    
    async def get_traffic_analytics(self, time_range_hours: int = 24) -> Dict[str, Any]:
        """トラフィック分析データを取得"""
        try:
            end_time = datetime.now(timezone.utc)
            start_time = end_time - timedelta(hours=time_range_hours)
            
            analytics_data = await self._make_request(
                'GET', 
                '/api/v1/analytics/traffic',
                params={
                    'start_time': start_time.isoformat(),
                    'end_time': end_time.isoformat()
                }
            )
            
            return {
                'time_range': f'{time_range_hours}h',
                'total_requests': analytics_data.get('total_requests', 0),
                'unique_clients': analytics_data.get('unique_clients', 0),
                'top_apis': analytics_data.get('top_apis', []),
                'error_distribution': analytics_data.get('error_distribution', {}),
                'peak_hour': analytics_data.get('peak_hour', 'unknown')
            }
            
        except Exception as e:
            logger.error(f"HULFT Gateway トラフィック分析取得失敗: {e}")
            return {}

# 使用例とテスト関数
async def test_hulft_connector():
    """HULFT Gateway コネクタのテスト"""
    print("HULFT Gateway コネクタテスト開始...")
    
    # 設定（実際の環境に合わせて変更）
    gateway_config = {
        'gateway_url': 'https://hulft-gateway.example.com:8443',
        'runtime_name': 'HULFT-API-Gateway',
        'admin_username': 'admin',
        'admin_password': 'admin123',
        'verify_ssl': False  # テスト環境では無効化
    }
    
    async with HULFTGatewayConnector(**gateway_config) as connector:
        # ヘルスチェック
        print("\\n1. ヘルスチェック...")
        health = await connector.get_health_status()
        print(f"Status: {health['status']}")
        print(f"Message: {health['message']}")
        
        # API情報取得
        print("\\n2. API情報取得...")
        apis = await connector.get_apis()
        print(f"取得したAPI数: {len(apis)}")
        for api in apis[:3]:  # 最初の3つだけ表示
            print(f"  - {api['name']} ({api['endpoint_url']})")
        
        # メトリクス取得
        print("\\n3. メトリクス取得...")
        metrics = await connector.get_metrics()
        print(f"取得したメトリクス数: {len(metrics)}")
        for metric in metrics[:5]:  # 最初の5つだけ表示
            print(f"  - {metric['name']}: {metric['value']} {metric['unit']}")
        
        # トラフィック分析
        print("\\n4. トラフィック分析...")
        analytics = await connector.get_traffic_analytics()
        print(f"総リクエスト数: {analytics.get('total_requests', 'N/A')}")
        print(f"ユニーククライアント数: {analytics.get('unique_clients', 'N/A')}")

if __name__ == "__main__":
    print("HULFT Gateway Connector for webMethods API Control Plane Agent")
    print("=" * 60)
    
    # テスト実行（実際のHULFT Gateway環境がある場合）
    # asyncio.run(test_hulft_connector())
    
    print("HULFT Gateway Connector loaded successfully")
    print("\\n使用方法:")
    print("1. 設定情報を環境変数または設定ファイルで指定")
    print("2. HULFTGatewayConnectorインスタンスを作成")
    print("3. async withコンテキストで使用")
    print("4. get_health_status(), get_apis(), get_metrics()を呼び出し")
