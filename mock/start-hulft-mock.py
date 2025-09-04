"""
HULFT API Gateway Mock Server
webMethods Agent のテスト用モックサーバー

実際のHULFT API Gateway環境がなくても、Agent の開発・テストが可能になります。
"""

import asyncio
import json
import logging
import random
import time
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Any, Optional
from aiohttp import web, BasicAuth
import aiohttp_cors
import uuid
import base64

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class HULFTGatewayMockServer:
    """HULFT API Gateway モックサーバー"""
    
    def __init__(self, port: int = 8443):
        self.port = port
        self.app = web.Application()
        self.auth_tokens: Dict[str, Dict] = {}  # トークン管理
        self.api_data = self._generate_sample_apis()
        self.metrics_data = self._generate_sample_metrics()
        self.server_start_time = datetime.now(timezone.utc)
        
        # 認証情報 (実際の環境では外部設定)
        self.valid_credentials = {
            'admin': 'admin123',
            'testuser': 'password123',
            'hulftadmin': 'hulft2024'
        }
        
        self._setup_routes()
    
    def _setup_routes(self):
        """APIルートの設定"""
        # CORS設定
        cors = aiohttp_cors.setup(self.app, defaults={
            "*": aiohttp_cors.ResourceOptions(
                allow_credentials=True,
                expose_headers="*",
                allow_headers="*",
                allow_methods="*"
            )
        })
        
        # 認証エンドポイント
        self.app.router.add_post('/api/v1/auth/login', self.login)
        self.app.router.add_post('/api/v1/auth/logout', self.logout)
        self.app.router.add_get('/api/v1/auth/verify', self.verify_token)
        
        # システム情報エンドポイント
        self.app.router.add_get('/api/v1/health', self.get_health)
        self.app.router.add_get('/api/v1/system/status', self.get_system_status)
        self.app.router.add_get('/api/v1/system/info', self.get_system_info)
        
        # API管理エンドポイント
        self.app.router.add_get('/api/v1/apis', self.get_apis)
        self.app.router.add_get('/api/v1/apis/{api_id}', self.get_api_detail)
        self.app.router.add_post('/api/v1/apis', self.create_api)
        self.app.router.add_put('/api/v1/apis/{api_id}', self.update_api)
        self.app.router.add_delete('/api/v1/apis/{api_id}', self.delete_api)
        
        # サービス管理エンドポイント（API別名）
        self.app.router.add_get('/api/v1/services', self.get_services)
        
        # メトリクスエンドポイント
        self.app.router.add_get('/api/v1/metrics/system', self.get_system_metrics)
        self.app.router.add_get('/api/v1/metrics/apis', self.get_api_metrics)
        self.app.router.add_get('/api/v1/metrics/performance', self.get_performance_metrics)
        
        # 分析エンドポイント
        self.app.router.add_get('/api/v1/analytics/traffic', self.get_traffic_analytics)
        self.app.router.add_get('/api/v1/analytics/errors', self.get_error_analytics)
        
        # 設定エンドポイント
        self.app.router.add_get('/api/v1/config/general', self.get_config)
        self.app.router.add_put('/api/v1/config/general', self.update_config)
        
        # ダッシュボードエンドポイント
        self.app.router.add_get('/api/v1/dashboard/summary', self.get_dashboard_summary)
        
        # 実際のAPIエンドポイント（登録されたAPIのモック）
        self.app.router.add_route('*', '/api/users/{path:.*}', self.mock_user_api)
        self.app.router.add_route('*', '/api/orders/{path:.*}', self.mock_order_api)
        self.app.router.add_route('*', '/api/products/{path:.*}', self.mock_product_api)
        
        # すべてのルートにCORSを適用
        for route in list(self.app.router.routes()):
            cors.add(route)
    
    def _generate_sample_apis(self) -> List[Dict]:
        """サンプルAPI データ生成"""
        return [
            {
                'id': 'user-api-001',
                'name': 'User Management API',
                'version': '1.2.0',
                'basePath': '/api/users',
                'description': 'ユーザー管理API - 登録、更新、削除機能',
                'enabled': True,
                'methods': ['GET', 'POST', 'PUT', 'DELETE'],
                'authentication': 'Bearer Token',
                'rateLimit': '1000/hour',
                'createdAt': '2024-01-15T10:00:00Z',
                'updatedAt': '2024-03-10T14:30:00Z',
                'tags': ['user-management', 'core-api'],
                'endpoints': [
                    {'path': '/api/users', 'method': 'GET', 'description': 'ユーザー一覧取得'},
                    {'path': '/api/users', 'method': 'POST', 'description': 'ユーザー作成'},
                    {'path': '/api/users/{id}', 'method': 'GET', 'description': 'ユーザー詳細取得'},
                    {'path': '/api/users/{id}', 'method': 'PUT', 'description': 'ユーザー更新'},
                    {'path': '/api/users/{id}', 'method': 'DELETE', 'description': 'ユーザー削除'}
                ]
            },
            {
                'id': 'order-api-002',
                'name': 'Order Processing API',
                'version': '2.1.0',
                'basePath': '/api/orders',
                'description': '注文処理API - 注文管理と決済処理',
                'enabled': True,
                'methods': ['GET', 'POST', 'PATCH'],
                'authentication': 'API Key',
                'rateLimit': '500/hour',
                'createdAt': '2024-02-01T09:15:00Z',
                'updatedAt': '2024-03-15T11:45:00Z',
                'tags': ['order-management', 'payment'],
                'endpoints': [
                    {'path': '/api/orders', 'method': 'GET', 'description': '注文一覧取得'},
                    {'path': '/api/orders', 'method': 'POST', 'description': '注文作成'},
                    {'path': '/api/orders/{id}', 'method': 'GET', 'description': '注文詳細取得'},
                    {'path': '/api/orders/{id}/status', 'method': 'PATCH', 'description': '注文ステータス更新'}
                ]
            },
            {
                'id': 'product-api-003',
                'name': 'Product Catalog API',
                'version': '1.5.2',
                'basePath': '/api/products',
                'description': '商品カタログAPI - 商品情報の管理',
                'enabled': True,
                'methods': ['GET', 'POST', 'PUT'],
                'authentication': 'Basic Auth',
                'rateLimit': '2000/hour',
                'createdAt': '2024-01-10T08:30:00Z',
                'updatedAt': '2024-03-08T16:20:00Z',
                'tags': ['product-catalog', 'inventory'],
                'endpoints': [
                    {'path': '/api/products', 'method': 'GET', 'description': '商品一覧取得'},
                    {'path': '/api/products/{id}', 'method': 'GET', 'description': '商品詳細取得'},
                    {'path': '/api/products', 'method': 'POST', 'description': '商品作成'},
                    {'path': '/api/products/{id}', 'method': 'PUT', 'description': '商品更新'}
                ]
            },
            {
                'id': 'notification-api-004',
                'name': 'Notification Service API',
                'version': '1.0.3',
                'basePath': '/api/notifications',
                'description': '通知サービスAPI - メール・SMS送信',
                'enabled': False,
                'methods': ['POST'],
                'authentication': 'OAuth2',
                'rateLimit': '100/hour',
                'createdAt': '2024-02-20T13:00:00Z',
                'updatedAt': '2024-03-01T10:15:00Z',
                'tags': ['notification', 'messaging'],
                'endpoints': [
                    {'path': '/api/notifications/email', 'method': 'POST', 'description': 'メール送信'},
                    {'path': '/api/notifications/sms', 'method': 'POST', 'description': 'SMS送信'}
                ]
            }
        ]
    
    def _generate_sample_metrics(self) -> Dict:
        """サンプルメトリクス データ生成"""
        current_time = datetime.now(timezone.utc)
        
        return {
            'system': {
                'cpu_usage': round(random.uniform(20, 80), 2),
                'memory_usage': round(random.uniform(40, 90), 2),
                'disk_usage': round(random.uniform(30, 70), 2),
                'network_in': round(random.uniform(100, 1000), 2),
                'network_out': round(random.uniform(50, 500), 2),
                'total_requests': random.randint(10000, 50000),
                'error_count': random.randint(10, 100),
                'uptime_seconds': int((current_time - self.server_start_time).total_seconds())
            },
            'apis': [
                {
                    'api_name': 'User Management API',
                    'api_id': 'user-api-001',
                    'request_count': random.randint(500, 2000),
                    'avg_response_time': round(random.uniform(50, 300), 2),
                    'min_response_time': round(random.uniform(20, 50), 2),
                    'max_response_time': round(random.uniform(200, 500), 2),
                    'error_rate': round(random.uniform(0.5, 5.0), 2),
                    'success_rate': round(100 - random.uniform(0.5, 5.0), 2),
                    'last_request': (current_time - timedelta(minutes=random.randint(1, 60))).isoformat()
                },
                {
                    'api_name': 'Order Processing API', 
                    'api_id': 'order-api-002',
                    'request_count': random.randint(300, 1500),
                    'avg_response_time': round(random.uniform(100, 400), 2),
                    'min_response_time': round(random.uniform(30, 80), 2),
                    'max_response_time': round(random.uniform(300, 800), 2),
                    'error_rate': round(random.uniform(1.0, 8.0), 2),
                    'success_rate': round(100 - random.uniform(1.0, 8.0), 2),
                    'last_request': (current_time - timedelta(minutes=random.randint(1, 30))).isoformat()
                },
                {
                    'api_name': 'Product Catalog API',
                    'api_id': 'product-api-003', 
                    'request_count': random.randint(800, 3000),
                    'avg_response_time': round(random.uniform(30, 150), 2),
                    'min_response_time': round(random.uniform(10, 30), 2),
                    'max_response_time': round(random.uniform(100, 300), 2),
                    'error_rate': round(random.uniform(0.1, 2.0), 2),
                    'success_rate': round(100 - random.uniform(0.1, 2.0), 2),
                    'last_request': (current_time - timedelta(minutes=random.randint(1, 15))).isoformat()
                }
            ],
            'performance': {
                'throughput': round(random.uniform(50, 200), 2),
                'avg_response_time': round(random.uniform(100, 300), 2),
                'p95_response_time': round(random.uniform(200, 500), 2),
                'p99_response_time': round(random.uniform(400, 800), 2),
                'concurrent_connections': random.randint(50, 200),
                'queue_size': random.randint(0, 50)
            }
        }
    
    def _verify_auth(self, request) -> Optional[Dict]:
        """認証確認"""
        # Bearer Token認証
        auth_header = request.headers.get('Authorization')
        if auth_header and auth_header.startswith('Bearer '):
            token = auth_header[7:]
            if token in self.auth_tokens:
                token_data = self.auth_tokens[token]
                # トークンの有効期限確認
                if datetime.now(timezone.utc) < token_data['expires']:
                    return token_data
                else:
                    # 期限切れトークンを削除
                    del self.auth_tokens[token]
        
        # Basic認証
        try:
            auth = BasicAuth.decode(request.headers.get('Authorization', ''))
            if auth.login in self.valid_credentials:
                if self.valid_credentials[auth.login] == auth.password:
                    return {
                        'username': auth.login,
                        'auth_type': 'basic',
                        'permissions': ['read', 'write'] if auth.login == 'admin' else ['read']
                    }
        except:
            pass
        
        return None
    
    def _require_auth(self, handler):
        """認証デコレータ"""
        async def wrapper(request):
            auth_data = self._verify_auth(request)
            if not auth_data:
                return web.json_response({
                    'error': 'Unauthorized',
                    'message': 'Valid authentication required'
                }, status=401)
            
            request.auth_data = auth_data
            return await handler(request)
        return wrapper
    
    # === 認証エンドポイント ===
    
    async def login(self, request):
        """ログイン"""
        try:
            data = await request.json()
            username = data.get('username')
            password = data.get('password')
            
            if username in self.valid_credentials and self.valid_credentials[username] == password:
                # トークン生成
                token = str(uuid.uuid4())
                expires = datetime.now(timezone.utc) + timedelta(hours=24)
                
                self.auth_tokens[token] = {
                    'username': username,
                    'expires': expires,
                    'permissions': ['read', 'write'] if username == 'admin' else ['read'],
                    'auth_type': 'token'
                }
                
                logger.info(f"User '{username}' logged in successfully")
                
                return web.json_response({
                    'success': True,
                    'token': token,
                    'access_token': token,  # 互換性のため
                    'token_type': 'Bearer',
                    'expires_in': 86400,
                    'expires_at': expires.isoformat(),
                    'user': {
                        'username': username,
                        'permissions': self.auth_tokens[token]['permissions']
                    }
                })
            else:
                logger.warning(f"Failed login attempt for user '{username}'")
                return web.json_response({
                    'error': 'Invalid credentials',
                    'message': 'Username or password is incorrect'
                }, status=401)
                
        except Exception as e:
            logger.error(f"Login error: {e}")
            return web.json_response({
                'error': 'Bad request',
                'message': 'Invalid request format'
            }, status=400)
    
    async def logout(self, request):
        """ログアウト"""
        auth_data = self._verify_auth(request)
        if auth_data and auth_data.get('auth_type') == 'token':
            # トークンを削除
            auth_header = request.headers.get('Authorization', '')
            if auth_header.startswith('Bearer '):
                token = auth_header[7:]
                if token in self.auth_tokens:
                    del self.auth_tokens[token]
        
        return web.json_response({'success': True, 'message': 'Logged out successfully'})
    
    async def verify_token(self, request):
        """トークン検証"""
        auth_data = self._verify_auth(request)
        if auth_data:
            return web.json_response({
                'valid': True,
                'user': {
                    'username': auth_data['username'],
                    'permissions': auth_data.get('permissions', [])
                }
            })
        else:
            return web.json_response({'valid': False}, status=401)
    
    # === システム情報エンドポイント ===
    
    async def get_health(self, request):
        """ヘルスチェック"""
        uptime_seconds = int((datetime.now(timezone.utc) - self.server_start_time).total_seconds())
        uptime_days = uptime_seconds // 86400
        uptime_hours = (uptime_seconds % 86400) // 3600
        uptime_minutes = (uptime_seconds % 3600) // 60
        
        # ランダムに時々不健全状態をシミュレート
        is_healthy = random.random() > 0.1  # 90%の確率で健全
        
        return web.json_response({
            'status': 'UP' if is_healthy else 'DEGRADED',
            'message': 'HULFT API Gateway is running' if is_healthy else 'Some services experiencing issues',
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'version': '2.1.0',
            'uptime': f'{uptime_days}d {uptime_hours}h {uptime_minutes}m',
            'uptime_seconds': uptime_seconds,
            'memory_usage': f'{random.randint(40, 80)}%',
            'cpu_usage': f'{random.randint(10, 60)}%',
            'active_connections': random.randint(10, 100),
            'services': {
                'database': 'UP' if random.random() > 0.05 else 'DOWN',
                'cache': 'UP' if random.random() > 0.03 else 'DOWN',
                'message_queue': 'UP' if random.random() > 0.02 else 'DOWN'
            }
        })
    
    @_require_auth
    async def get_system_status(self, request):
        """システムステータス詳細"""
        return web.json_response({
            'status': 'RUNNING',
            'server_time': datetime.now(timezone.utc).isoformat(),
            'system_info': {
                'os': 'Linux Ubuntu 20.04',
                'java_version': '11.0.16',
                'hulft_version': '2.1.0',
                'build_date': '2024-03-01'
            },
            'resource_usage': {
                'cpu_cores': 8,
                'cpu_usage_percent': random.randint(15, 45),
                'memory_total_mb': 16384,
                'memory_used_mb': random.randint(4000, 8000),
                'disk_total_gb': 500,
                'disk_used_gb': random.randint(100, 300)
            },
            'network': {
                'interfaces': [
                    {'name': 'eth0', 'ip': '192.168.1.100', 'status': 'UP'},
                    {'name': 'lo', 'ip': '127.0.0.1', 'status': 'UP'}
                ]
            }
        })
    
    @_require_auth
    async def get_system_info(self, request):
        """システム情報"""
        return web.json_response({
            'product_name': 'HULFT API Gateway',
            'version': '2.1.0',
            'build_number': '20240301-001',
            'license': {
                'type': 'Enterprise',
                'expires': '2025-12-31',
                'max_apis': 1000,
                'max_requests_per_day': 1000000
            },
            'features': [
                'API Management',
                'Rate Limiting',
                'Authentication', 
                'Analytics',
                'Load Balancing',
                'Caching'
            ]
        })
    
    # === API管理エンドポイント ===
    
    @_require_auth
    async def get_apis(self, request):
        """API一覧取得"""
        return web.json_response({
            'apis': self.api_data,
            'total': len(self.api_data),
            'enabled': len([api for api in self.api_data if api['enabled']]),
            'disabled': len([api for api in self.api_data if not api['enabled']])
        })
    
    @_require_auth
    async def get_services(self, request):
        """サービス一覧取得（APIs のエイリアス）"""
        return web.json_response({
            'services': self.api_data,
            'total': len(self.api_data)
        })
    
    @_require_auth
    async def get_api_detail(self, request):
        """API詳細取得"""
        api_id = request.match_info['api_id']
        
        for api in self.api_data:
            if api['id'] == api_id:
                # 詳細情報を追加
                api_detail = api.copy()
                api_detail.update({
                    'operations': api['endpoints'],
                    'security': {
                        'authentication': api['authentication'],
                        'rate_limit': api['rateLimit'],
                        'cors_enabled': True,
                        'https_required': True
                    },
                    'monitoring': {
                        'health_check_enabled': True,
                        'logging_enabled': True,
                        'metrics_enabled': True
                    }
                })
                return web.json_response(api_detail)
        
        return web.json_response({
            'error': 'API not found',
            'message': f'API with ID {api_id} does not exist'
        }, status=404)
    
    @_require_auth 
    async def create_api(self, request):
        """API作成"""
        try:
            data = await request.json()
            
            # 新しいAPI作成
            new_api = {
                'id': f"api-{int(time.time())}",
                'name': data.get('name', 'New API'),
                'version': data.get('version', '1.0.0'),
                'basePath': data.get('basePath', '/api/new'),
                'description': data.get('description', ''),
                'enabled': data.get('enabled', True),
                'methods': data.get('methods', ['GET']),
                'authentication': data.get('authentication', 'Bearer Token'),
                'rateLimit': data.get('rateLimit', '1000/hour'),
                'createdAt': datetime.now(timezone.utc).isoformat(),
                'updatedAt': datetime.now(timezone.utc).isoformat(),
                'tags': data.get('tags', []),
                'endpoints': data.get('endpoints', [])
            }
            
            self.api_data.append(new_api)
            logger.info(f"Created new API: {new_api['name']}")
            
            return web.json_response(new_api, status=201)
            
        except Exception as e:
            logger.error(f"API creation error: {e}")
            return web.json_response({
                'error': 'Bad request',
                'message': 'Invalid API data'
            }, status=400)
    
    @_require_auth
    async def update_api(self, request):
        """API更新"""
        api_id = request.match_info['api_id']
        
        try:
            data = await request.json()
            
            for i, api in enumerate(self.api_data):
                if api['id'] == api_id:
                    # API更新
                    self.api_data[i].update(data)
                    self.api_data[i]['updatedAt'] = datetime.now(timezone.utc).isoformat()
                    
                    logger.info(f"Updated API: {api_id}")
                    return web.json_response(self.api_data[i])
            
            return web.json_response({
                'error': 'API not found',
                'message': f'API with ID {api_id} does not exist'
            }, status=404)
            
        except Exception as e:
            logger.error(f"API update error: {e}")
            return web.json_response({
                'error': 'Bad request',
                'message': 'Invalid update data'
            }, status=400)
    
    @_require_auth
    async def delete_api(self, request):
        """API削除"""
        api_id = request.match_info['api_id']
        
        for i, api in enumerate(self.api_data):
            if api['id'] == api_id:
                deleted_api = self.api_data.pop(i)
                logger.info(f"Deleted API: {api_id}")
                return web.json_response({
                    'success': True,
                    'message': f'API {api_id} deleted successfully',
                    'deleted_api': deleted_api
                })
        
        return web.json_response({
            'error': 'API not found',
            'message': f'API with ID {api_id} does not exist'
        }, status=404)
    
    # === メトリクスエンドポイント ===
    
    @_require_auth
    async def get_system_metrics(self, request):
        """システムメトリクス取得"""
        # 動的にメトリクスを更新
        metrics = self._generate_sample_metrics()
        return web.json_response(metrics['system'])
    
    @_require_auth
    async def get_api_metrics(self, request):
        """APIメトリクス取得"""
        metrics = self._generate_sample_metrics()
        return web.json_response({
            'data': metrics['apis'],
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'total_apis': len(metrics['apis'])
        })
    
    @_require_auth
    async def get_performance_metrics(self, request):
        """パフォーマンスメトリクス取得"""
        metrics = self._generate_sample_metrics()
        return web.json_response(metrics['performance'])
    
    # === 分析エンドポイント ===
    
    @_require_auth
    async def get_traffic_analytics(self, request):
        """トラフィック分析"""
        start_time = request.query.get('start_time')
        end_time = request.query.get('end_time')
        
        return web.json_response({
            'time_range': {
                'start': start_time or (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat(),
                'end': end_time or datetime.now(timezone.utc).isoformat()
            },
            'total_requests': random.randint(10000, 100000),
            'unique_clients': random.randint(100, 1000),
            'top_apis': [
                {'name': 'User Management API', 'requests': random.randint(2000, 5000)},
                {'name': 'Product Catalog API', 'requests': random.randint(1500, 4000)},
                {'name': 'Order Processing API', 'requests': random.randint(1000, 3000)}
            ],
            'error_distribution': {
                '400': random.randint(10, 50),
                '401': random.randint(5, 20),
                '403': random.randint(2, 10),
                '404': random.randint(20, 80),
                '500': random.randint(1, 10),
                '502': random.randint(0, 5),
                '503': random.randint(0, 3)
            },
            'peak_hour': random.randint(9, 17),
            'geographic_distribution': [
                {'country': 'Japan', 'requests': random.randint(5000, 15000)},
                {'country': 'USA', 'requests': random.randint(2000, 8000)},
                {'country': 'South Korea', 'requests': random.randint(1000, 5000)},
                {'country': 'China', 'requests': random.randint(800, 3000)}
            ]
        })
    
    @_require_auth
    async def get_error_analytics(self, request):
        """エラー分析"""
        return web.json_response({
            'error_summary': {
                'total_errors': random.randint(100, 1000),
                'error_rate': round(random.uniform(0.5, 5.0), 2),
                'most_common_error': '404 Not Found',
                'error_trend': 'decreasing'
            },
            'error_details': [
                {
                    'error_code': 404,
                    'count': random.randint(50, 200),
                    'message': 'Endpoint not found',
                    'affected_apis': ['User Management API', 'Product Catalog API']
                },
                {
                    'error_code': 401,
                    'count': random.randint(20, 80),
                    'message': 'Unauthorized access',
                    'affected_apis': ['Order Processing API']
                },
                {
                    'error_code': 500,
                    'count': random.randint(5, 30),
                    'message': 'Internal server error',
                    'affected_apis': ['All APIs']
                }
            ],
            'error_timeline': [
                {'hour': h, 'errors': random.randint(0, 20)}
                for h in range(24)
            ]
        })
    
    # === 設定エンドポイント ===
    
    @_require_auth
    async def get_config(self, request):
        """設定情報取得"""
        return web.json_response({
            'general': {
                'gateway_name': 'HULFT API Gateway',
                'timezone': 'Asia/Tokyo',
                'log_level': 'INFO',
                'max_request_size': '10MB',
                'request_timeout': 30,
                'enable_cors': True,
                'enable_ssl': True
            },
            'security': {
                'default_auth': 'Bearer Token',
                'session_timeout': 3600,
                'password_policy': 'strong',
                'enable_2fa': False
            },
            'monitoring': {
                'metrics_retention_days': 90,
                'enable_detailed_logs': True,
                'alert_thresholds': {
                    'error_rate': 5.0,
                    'response_time': 1000,
                    'cpu_usage': 80
                }
            }
        })
    
    @_require_auth
    async def update_config(self, request):
        """設定更新"""
        try:
            data = await request.json()
            logger.info(f"Configuration updated by {request.auth_data['username']}")
            
            return web.json_response({
                'success': True,
                'message': 'Configuration updated successfully',
                'updated_at': datetime.now(timezone.utc).isoformat()
            })
        except Exception as e:
            return web.json_response({
                'error': 'Bad request',
                'message': 'Invalid configuration data'
            }, status=400)
    
    # === ダッシュボードエンドポイント ===
    
    @_require_auth
    async def get_dashboard_summary(self, request):
        """ダッシュボード用サマリー"""
        metrics = self._generate_sample_metrics()
        
        return web.json_response({
            'summary': {
                'total_apis': len(self.api_data),
                'active_apis': len([api for api in self.api_data if api['enabled']]),
                'total_requests_today': random.randint(5000, 20000),
                'average_response_time': metrics['performance']['avg_response_time'],
                'error_rate': round(random.uniform(0.5, 3.0), 2),
                'system_health': 'Good'
            },
            'recent_activity': [
                {
                    'timestamp': (datetime.now(timezone.utc) - timedelta(minutes=random.randint(1, 60))).isoformat(),
                    'event': 'API Request',
                    'api': random.choice(self.api_data)['name'],
                    'status': random.choice(['Success', 'Success', 'Success', 'Error'])
                }
                for _ in range(10)
            ],
            'top_apis': [
                {
                    'name': api['name'],
                    'requests': random.randint(100, 2000),
                    'avg_response_time': round(random.uniform(50, 300), 2)
                }
                for api in self.api_data[:3]
            ],
            'alerts': [
                {
                    'level': 'warning',
                    'message': 'High response time detected on User Management API',
                    'timestamp': (datetime.now(timezone.utc) - timedelta(minutes=15)).isoformat()
                },
                {
                    'level': 'info', 
                    'message': 'New API registered: Product Catalog API',
                    'timestamp': (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat()
                }
            ] if random.random() > 0.3 else []
        })
    
    # === 実際のAPIエンドポイント（モック） ===
    
    async def mock_user_api(self, request):
        """ユーザー管理API のモック"""
        method = request.method
        path = request.match_info.get('path', '')
        
        # リクエスト処理時間をシミュレート
        await asyncio.sleep(random.uniform(0.05, 0.3))
        
        # 時々エラーを返す
        if random.random() < 0.05:  # 5%の確率でエラー
            return web.json_response({
                'error': 'Internal Server Error',
                'message': 'Simulated error for testing'
            }, status=500)
        
        if method == 'GET':
            if not path:
                # ユーザー一覧
                return web.json_response({
                    'users': [
                        {'id': i, 'name': f'User {i}', 'email': f'user{i}@example.com'}
                        for i in range(1, 11)
                    ],
                    'total': 10,
                    'page': 1,
                    'limit': 10
                })
            else:
                # 特定ユーザー
                user_id = path
                return web.json_response({
                    'id': user_id,
                    'name': f'User {user_id}',
                    'email': f'user{user_id}@example.com',
                    'created_at': '2024-01-15T10:00:00Z',
                    'updated_at': '2024-03-10T14:30:00Z'
                })
        
        elif method == 'POST':
            data = await request.json() if request.content_type == 'application/json' else {}
            return web.json_response({
                'id': random.randint(100, 999),
                'message': 'User created successfully',
                'data': data
            }, status=201)
        
        elif method == 'PUT':
            data = await request.json() if request.content_type == 'application/json' else {}
            return web.json_response({
                'id': path,
                'message': 'User updated successfully',
                'data': data
            })
        
        elif method == 'DELETE':
            return web.json_response({
                'message': f'User {path} deleted successfully'
            })
        
        return web.json_response({'error': 'Method not supported'}, status=405)
    
    async def mock_order_api(self, request):
        """注文処理API のモック"""
        method = request.method
        path = request.match_info.get('path', '')
        
        await asyncio.sleep(random.uniform(0.1, 0.4))
        
        if random.random() < 0.08:  # 8%の確率でエラー
            return web.json_response({
                'error': 'Payment Processing Error',
                'message': 'Unable to process payment at this time'
            }, status=502)
        
        if method == 'GET':
            if not path:
                return web.json_response({
                    'orders': [
                        {
                            'id': f'ORD-{1000 + i}',
                            'customer': f'Customer {i}',
                            'total': round(random.uniform(100, 10000), 2),
                            'status': random.choice(['pending', 'processing', 'completed', 'cancelled'])
                        }
                        for i in range(1, 21)
                    ],
                    'total': 20
                })
            else:
                return web.json_response({
                    'id': f'ORD-{path}',
                    'customer': f'Customer {path}',
                    'items': [
                        {'product': f'Product {i}', 'quantity': random.randint(1, 5), 'price': round(random.uniform(10, 100), 2)}
                        for i in range(1, 4)
                    ],
                    'total': round(random.uniform(100, 1000), 2),
                    'status': 'completed',
                    'created_at': '2024-03-15T09:30:00Z'
                })
        
        elif method == 'POST':
            data = await request.json() if request.content_type == 'application/json' else {}
            return web.json_response({
                'id': f'ORD-{random.randint(2000, 9999)}',
                'message': 'Order created successfully',
                'status': 'pending',
                'data': data
            }, status=201)
        
        return web.json_response({'error': 'Method not supported'}, status=405)
    
    async def mock_product_api(self, request):
        """商品カタログAPI のモック"""
        method = request.method
        path = request.match_info.get('path', '')
        
        await asyncio.sleep(random.uniform(0.03, 0.15))
        
        if random.random() < 0.02:  # 2%の確率でエラー
            return web.json_response({
                'error': 'Database Connection Error',
                'message': 'Unable to fetch product information'
            }, status=503)
        
        if method == 'GET':
            if not path:
                return web.json_response({
                    'products': [
                        {
                            'id': f'PROD-{100 + i}',
                            'name': f'Product {i}',
                            'price': round(random.uniform(10, 500), 2),
                            'category': random.choice(['Electronics', 'Clothing', 'Books', 'Home']),
                            'in_stock': random.choice([True, False])
                        }
                        for i in range(1, 51)
                    ],
                    'total': 50,
                    'categories': ['Electronics', 'Clothing', 'Books', 'Home']
                })
            else:
                return web.json_response({
                    'id': f'PROD-{path}',
                    'name': f'Product {path}',
                    'description': f'Description for Product {path}',
                    'price': round(random.uniform(10, 500), 2),
                    'category': random.choice(['Electronics', 'Clothing', 'Books', 'Home']),
                    'in_stock': True,
                    'images': [f'image{i}.jpg' for i in range(1, 4)],
                    'specifications': {
                        'weight': f'{random.randint(100, 2000)}g',
                        'dimensions': f'{random.randint(10, 50)}x{random.randint(10, 30)}x{random.randint(5, 20)}cm',
                        'color': random.choice(['Red', 'Blue', 'Green', 'Black', 'White'])
                    }
                })
        
        return web.json_response({'error': 'Method not supported'}, status=405)
    
    # === サーバー起動・停止 ===
    
    async def start_server(self):
        """サーバー起動"""
        runner = web.AppRunner(self.app)
        await runner.setup()
        
        site = web.TCPSite(runner, '0.0.0.0', self.port)
        await site.start()
        
        logger.info(f"🚀 HULFT API Gateway Mock Server started on port {self.port}")
        logger.info(f"📊 Dashboard: http://localhost:{self.port}/api/v1/dashboard/summary")
        logger.info(f"🔐 Login: POST http://localhost:{self.port}/api/v1/auth/login")
        logger.info(f"❤️  Health: http://localhost:{self.port}/api/v1/health")
        logger.info(f"📋 APIs: http://localhost:{self.port}/api/v1/apis")
        logger.info("")
        logger.info("認証情報:")
        for username, password in self.valid_credentials.items():
            logger.info(f"  Username: {username}, Password: {password}")
        logger.info("")
        logger.info("🛑 停止するには Ctrl+C を押してください")
        
        return runner

def main():
    """メイン実行関数"""
    import argparse
    import signal
    import sys
    
    parser = argparse.ArgumentParser(description='HULFT API Gateway Mock Server')
    parser.add_argument('--port', type=int, default=8443, help='サーバーポート (default: 8443)')
    parser.add_argument('--log-level', default='INFO', choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'], 
                       help='ログレベル (default: INFO)')
    args = parser.parse_args()
    
    # ログレベル設定
    logging.getLogger().setLevel(getattr(logging, args.log_level))
    
    # サーバー作成
    server = HULFTGatewayMockServer(port=args.port)
    
    # シグナルハンドラ設定
    def signal_handler(sig, frame):
        print(f"\n\n👋 シグナル {sig} を受信しました。サーバーを停止します...")
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # サーバー起動
    async def run_server():
        runner = await server.start_server()
        
        try:
            # 無限ループでサーバーを維持
            while True:
                await asyncio.sleep(1)
        except KeyboardInterrupt:
            print("\n👋 サーバーを停止中...")
        finally:
            await runner.cleanup()
    
    # イベントループ実行
    try:
        asyncio.run(run_server())
    except KeyboardInterrupt:
        print("👋 サーバーが停止されました")

if __name__ == "__main__":
    main()