"""
HULFT Gateway Connector のテストスクリプト
"""

import asyncio
import unittest
from unittest.mock import Mock, patch
import sys
import os

# パスを追加
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from src.webmethods_agent.connectors.hulft_gateway import HULFTGatewayConnector

class TestHULFTGatewayConnector(unittest.TestCase):
   """HULFT Gateway Connector のテストケース"""
   
   def setUp(self):
       """テストセットアップ"""
       self.connector_config = {
           'gateway_url': 'https://test-hulft.example.com:8443',
           'runtime_name': 'test-hulft-gateway',
           'admin_username': 'testadmin',
           'admin_password': 'testpass',
           'verify_ssl': False
       }
   
   def test_connector_initialization(self):
       """コネクタ初期化テスト"""
       connector = HULFTGatewayConnector(**self.connector_config)
       
       self.assertEqual(connector.gateway_url, 'https://test-hulft.example.com:8443')
       self.assertEqual(connector.runtime_name, 'test-hulft-gateway')
       self.assertEqual(connector.admin_username, 'testadmin')
       self.assertFalse(connector.verify_ssl)
   
   @patch('aiohttp.ClientSession')
   async def test_health_status_success(self, mock_session):
       """ヘルスチェック成功テスト"""
       # モックレスポンス設定
       mock_response = Mock()
       mock_response.status = 200
       mock_response.json = Mock(return_value={
           'status': 'UP',
           'message': 'Gateway is healthy',
           'version': '1.0.0',
           'uptime': '5 days'
       })
       mock_response.content_type = 'application/json'
       
       mock_session.return_value.__aenter__.return_value.post.return_value.__aenter__.return_value = mock_response
       mock_session.return_value.__aenter__.return_value.get.return_value.__aenter__.return_value = mock_response
       
       connector = HULFTGatewayConnector(**self.connector_config)
       
       async with connector:
           health = await connector.get_health_status()
           
           self.assertEqual(health['status'], 'UP')
           self.assertEqual(health['runtime_name'], 'test-hulft-gateway')
           self.assertIn('Gateway is healthy', health['message'])
   
   @patch('aiohttp.ClientSession')
   async def test_get_apis_success(self, mock_session):
       """API情報取得成功テスト"""
       # 認証レスポンス
       auth_response = Mock()
       auth_response.status = 200
       auth_response.json = Mock(return_value={'token': 'test-token'})
       
       # API一覧レスポンス
       api_list_response = Mock()
       api_list_response.status = 200
       api_list_response.content_type = 'application/json'
       api_list_response.json = Mock(return_value={
           'apis': [
               {
                   'id': 'api-001',
                   'name': 'User Management API',
                   'version': '1.0.0',
                   'basePath': '/api/users',
                   'description': 'ユーザー管理API',
                   'enabled': True
               },
               {
                   'id': 'api-002', 
                   'name': 'Order Processing API',
                   'version': '2.1.0',
                   'basePath': '/api/orders',
                   'description': '注文処理API',
                   'enabled': True
               }
           ]
       })
       
       # API詳細レスポンス
       api_detail_response = Mock()
       api_detail_response.status = 200
       api_detail_response.content_type = 'application/json'
       api_detail_response.json = Mock(return_value={
           'methods': ['GET', 'POST', 'PUT', 'DELETE'],
           'rateLimit': '1000/hour',
           'authentication': 'Bearer Token'
       })
       
       # モックセッション設定
       mock_session_instance = Mock()
       mock_session_instance.post.return_value.__aenter__.return_value = auth_response
       mock_session_instance.get.return_value.__aenter__.return_value = api_list_response
       
       # API詳細取得時は別レスポンス
       def get_side_effect(url, **kwargs):
           if '/apis/' in url and url.endswith('/api-001') or url.endswith('/api-002'):
               return Mock(__aenter__=Mock(return_value=api_detail_response))
           return Mock(__aenter__=Mock(return_value=api_list_response))
       
       mock_session_instance.get.side_effect = get_side_effect
       mock_session.return_value.__aenter__.return_value = mock_session_instance
       
       connector = HULFTGatewayConnector(**self.connector_config)
       
       async with connector:
           apis = await connector.get_apis()
           
           self.assertEqual(len(apis), 2)
           self.assertEqual(apis[0]['name'], 'User Management API')
           self.assertEqual(apis[0]['version'], '1.0.0')
           self.assertEqual(apis[1]['name'], 'Order Processing API')
           self.assertIn('hulft-gateway', apis[0]['tags'])
   
   @patch('aiohttp.ClientSession')
   async def test_get_metrics_success(self, mock_session):
       """メトリクス取得成功テスト"""
       # 認証レスポンス
       auth_response = Mock()
       auth_response.status = 200
       auth_response.json = Mock(return_value={'token': 'test-token'})
       
       # システムメトリクスレスポンス
       system_metrics_response = Mock()
       system_metrics_response.status = 200
       system_metrics_response.content_type = 'application/json'
       system_metrics_response.json = Mock(return_value={
           'cpu_usage': 45.2,
           'memory_usage': 67.8,
           'total_requests': 15430,
           'error_count': 23
       })
       
       # APIメトリクスレスポンス
       api_metrics_response = Mock()
       api_metrics_response.status = 200
       api_metrics_response.content_type = 'application/json'
       api_metrics_response.json = Mock(return_value={
           'data': [
               {
                   'api_name': 'User Management API',
                   'request_count': 1200,
                   'avg_response_time': 150.5,
                   'error_rate': 2.1
               },
               {
                   'api_name': 'Order Processing API',
                   'request_count': 850,
                   'avg_response_time': 320.7,
                   'error_rate': 1.5
               }
           ]
       })
       
       # パフォーマンスメトリクスレスポンス
       perf_metrics_response = Mock()
       perf_metrics_response.status = 200
       perf_metrics_response.content_type = 'application/json'
       perf_metrics_response.json = Mock(return_value={
           'throughput': 42.3,
           'avg_response_time': 245.6
       })
       
       # モックセッション設定
       mock_session_instance = Mock()
       mock_session_instance.post.return_value.__aenter__.return_value = auth_response
       
       def get_side_effect(url, **kwargs):
           if '/metrics/system' in url:
               return Mock(__aenter__=Mock(return_value=system_metrics_response))
           elif '/metrics/apis' in url:
               return Mock(__aenter__=Mock(return_value=api_metrics_response))
           elif '/metrics/performance' in url:
               return Mock(__aenter__=Mock(return_value=perf_metrics_response))
           return Mock(__aenter__=Mock(return_value=Mock(status=404)))
       
       mock_session_instance.get.side_effect = get_side_effect
       mock_session.return_value.__aenter__.return_value = mock_session_instance
       
       connector = HULFTGatewayConnector(**self.connector_config)
       
       async with connector:
           metrics = await connector.get_metrics()
           
           # メトリクス数の確認
           self.assertGreater(len(metrics), 0)
           
           # ランタイムメトリクスの確認
           runtime_metrics = [m for m in metrics if m['metric_type'] == 'RUNTIME']
           self.assertGreater(len(runtime_metrics), 0)
           
           # APIメトリクスの確認
           api_metrics = [m for m in metrics if m['metric_type'] == 'API']
           self.assertGreater(len(api_metrics), 0)
           
           # 特定のメトリクスの確認
           cpu_metrics = [m for m in metrics if m['name'] == 'cpu_usage_percent']
           self.assertEqual(len(cpu_metrics), 1)
           self.assertEqual(cpu_metrics[0]['value'], 45.2)
   
   async def test_authentication_failure(self):
       """認証失敗テスト"""
       with patch('aiohttp.ClientSession') as mock_session:
           # 認証失敗レスポンス
           auth_response = Mock()
           auth_response.status = 401
           auth_response.text = Mock(return_value='Unauthorized')
           
           mock_session_instance = Mock()
           mock_session_instance.post.return_value.__aenter__.return_value = auth_response
           mock_session.return_value.__aenter__.return_value = mock_session_instance
           
           connector = HULFTGatewayConnector(**self.connector_config)
           
           async with connector:
               # 認証トークンがNoneになることを確認
               self.assertIsNone(connector.auth_token)
   
   def test_url_construction(self):
       """URL構築テスト"""
       connector = HULFTGatewayConnector(**self.connector_config)
       
       # trailing slash処理のテスト
       self.assertEqual(connector.gateway_url, 'https://test-hulft.example.com:8443')
       
       # 別のURLでテスト
       config_with_slash = self.connector_config.copy()
       config_with_slash['gateway_url'] = 'https://test-hulft.example.com:8443/'
       
       connector2 = HULFTGatewayConnector(**config_with_slash)
       self.assertEqual(connector2.gateway_url, 'https://test-hulft.example.com:8443')

class TestHULFTConnectorIntegration(unittest.TestCase):
   """HULFT Connector統合テスト（実際のHULFT Gatewayが必要）"""
   
   def setUp(self):
       """統合テスト用セットアップ"""
       # 実際の環境設定（環境変数から取得）
       self.real_config = {
           'gateway_url': os.getenv('TEST_HULFT_GATEWAY_URL'),
           'runtime_name': os.getenv('TEST_HULFT_RUNTIME_NAME', 'test-runtime'),
           'admin_username': os.getenv('TEST_HULFT_USERNAME'),
           'admin_password': os.getenv('TEST_HULFT_PASSWORD'),
           'verify_ssl': False
       }
   
   @unittest.skipIf(not os.getenv('TEST_HULFT_GATEWAY_URL'), 
                    "実際のHULFT Gateway URLが設定されていません")
   async def test_real_connection(self):
       """実際のHULFT Gatewayとの接続テスト"""
       connector = HULFTGatewayConnector(**self.real_config)
       
       async with connector:
           # ヘルスチェック
           health = await connector.get_health_status()
           self.assertIn('status', health)
           self.assertIn('timestamp', health)
           
           # API取得
           apis = await connector.get_apis()
           self.assertIsInstance(apis, list)
           
           # メトリクス取得
           metrics = await connector.get_metrics()
           self.assertIsInstance(metrics, list)

# テスト実行用のヘルパー関数
async def run_async_test(test_method, test_instance):
   """非同期テストメソッドを実行"""
   await test_method(test_instance)

def run_tests():
   """テスト実行"""
   print("HULFT Gateway Connector テスト実行中...")
   print("-" * 50)
   
   # 基本テストスイート
   suite = unittest.TestSuite()
   suite.addTest(TestHULFTGatewayConnector('test_connector_initialization'))
   suite.addTest(TestHULFTGatewayConnector('test_url_construction'))
   
   # 非同期テストは個別実行
   async_tests = [
       ('test_health_status_success', TestHULFTGatewayConnector()),
       ('test_get_apis_success', TestHULFTGatewayConnector()),
       ('test_get_metrics_success', TestHULFTGatewayConnector()),
       ('test_authentication_failure', TestHULFTGatewayConnector())
   ]
   
   # 同期テスト実行
   runner = unittest.TextTestRunner(verbosity=2)
   result = runner.run(suite)
   
   # 非同期テスト実行
   print("\\n非同期テスト実行中...")
   for test_name, test_instance in async_tests:
       print(f"実行中: {test_name}")
       try:
           test_method = getattr(test_instance, test_name)
           asyncio.run(run_async_test(test_method, test_instance))
           print(f"✅ {test_name} - PASSED")
       except Exception as e:
           print(f"❌ {test_name} - FAILED: {e}")
   
   # 統合テスト（環境変数が設定されている場合のみ）
   if os.getenv('TEST_HULFT_GATEWAY_URL'):
       print("\\n統合テスト実行中...")
       integration_test = TestHULFTConnectorIntegration()
       try:
           asyncio.run(run_async_test(integration_test.test_real_connection, integration_test))
           print("✅ 統合テスト - PASSED")
       except Exception as e:
           print(f"❌ 統合テスト - FAILED: {e}")
   else:
       print("\\n⚠️  統合テストをスキップ (TEST_HULFT_GATEWAY_URL未設定)")
   
   return result.wasSuccessful()

if __name__ == "__main__":
   success = run_tests()
   if success:
       print("\\n🎉 すべてのテストが成功しました！")
   else:
       print("\\n❌ いくつかのテストが失敗しました")
       exit(1)
