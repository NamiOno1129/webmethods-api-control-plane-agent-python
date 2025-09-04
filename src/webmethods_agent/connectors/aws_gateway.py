"""
AWS API Gateway Connector for webMethods API Control Plane Agent
"""

import boto3
import asyncio
from typing import List, Dict, Any
from datetime import datetime, timezone, timedelta
import logging

logger = logging.getLogger(__name__)

class AWSGatewayConnector:
    """AWS API Gateway専用コネクタ"""
    
    def __init__(self, region_name: str, runtime_name: str, 
                 aws_access_key: str = None, aws_secret_key: str = None):
        self.region_name = region_name
        self.runtime_name = runtime_name
        
        # AWS クライアントの初期化
        session = boto3.Session(
            aws_access_key_id=aws_access_key,
            aws_secret_access_key=aws_secret_key,
            region_name=region_name
        )
        
        self.apigateway = session.client('apigateway')
        self.cloudwatch = session.client('cloudwatch')
        
    async def get_health_status(self):
        """AWS API Gatewayのヘルスステータスを取得"""
        try:
            # API Gateway サービスの応答性をテスト
            response = await asyncio.to_thread(
                self.apigateway.get_account
            )
            
            return {
                'runtime_name': self.runtime_name,
                'status': 'UP',
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'message': 'AWS API Gateway is accessible'
            }
            
        except Exception as e:
            logger.error(f"AWS API Gateway health check failed: {e}")
            return {
                'runtime_name': self.runtime_name,
                'status': 'DOWN',
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'message': f'Health check failed: {str(e)}'
            }
    
    async def get_apis(self):
        """AWS API GatewayからAPI情報を取得"""
        try:
            apis = []
            
            # REST APIの取得
            response = await asyncio.to_thread(
                self.apigateway.get_rest_apis
            )
            
            for api in response.get('items', []):
                api_id = api['id']
                api_name = api['name']
                
                asset = {
                    'id': api_id,
                    'name': api_name,
                    'version': '1.0.0',
                    'type': 'REST',
                    'description': api.get('description', ''),
                    'endpoint_url': f"https://{api_id}.execute-api.{self.region_name}.amazonaws.com",
                    'methods': ['GET', 'POST', 'PUT', 'DELETE'],
                    'status': 'ACTIVE',
                    'tags': [f'aws-region:{self.region_name}', f'api-id:{api_id}']
                }
                apis.append(asset)
            
            logger.info(f"Retrieved {len(apis)} APIs from AWS API Gateway")
            return apis
            
        except Exception as e:
            logger.error(f"Failed to get APIs from AWS API Gateway: {e}")
            return []

if __name__ == "__main__":
    print("AWS Gateway Connector loaded successfully")
