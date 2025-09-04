"""
HULFT API Gateway Mock Server
"""

import asyncio
import json
from datetime import datetime, timezone
from aiohttp import web
import random

class HULFTMockServer:
    def __init__(self, port=8443):
        self.port = port
        self.app = web.Application()
        self.setup_routes()
    
    def setup_routes(self):
        self.app.router.add_get('/api/v1/health', self.health)
        self.app.router.add_post('/api/v1/auth/login', self.login)
        self.app.router.add_get('/api/v1/apis', self.get_apis)
        self.app.router.add_get('/api/v1/metrics/system', self.get_system_metrics)
        self.app.router.add_get('/api/v1/metrics/apis', self.get_api_metrics)
    
    async def health(self, request):
        return web.json_response({
            'status': 'UP',
            'message': 'HULFT Mock Server is running',
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'version': '1.0.0'
        })
    
    async def login(self, request):
        try:
            data = await request.json()
            username = data.get('username')
            password = data.get('password')
            
            if username == 'admin' and password == 'admin123':
                return web.json_response({
                    'success': True,
                    'token': 'mock-token-12345',
                    'expires_in': 86400
                })
            else:
                return web.json_response({
                    'error': 'Invalid credentials'
                }, status=401)
        except:
            return web.json_response({
                'error': 'Bad request'
            }, status=400)
    
    async def get_apis(self, request):
        return web.json_response({
            'apis': [
                {
                    'id': 'user-api-001',
                    'name': 'User Management API',
                    'version': '1.2.0',
                    'basePath': '/api/users',
                    'description': 'User management API',
                    'enabled': True,
                    'methods': ['GET', 'POST', 'PUT', 'DELETE'],
                    'authentication': 'Bearer Token',
                    'rateLimit': '1000/hour'
                },
                {
                    'id': 'order-api-002', 
                    'name': 'Order Processing API',
                    'version': '2.1.0',
                    'basePath': '/api/orders',
                    'description': 'Order processing API',
                    'enabled': True,
                    'methods': ['GET', 'POST', 'PATCH'],
                    'authentication': 'API Key',
                    'rateLimit': '500/hour'
                }
            ],
            'total': 2
        })
    
    async def get_system_metrics(self, request):
        return web.json_response({
            'cpu_usage': round(random.uniform(20, 80), 2),
            'memory_usage': round(random.uniform(40, 90), 2),
            'total_requests': random.randint(1000, 5000),
            'error_count': random.randint(0, 50),
            'uptime_seconds': random.randint(3600, 86400)
        })
    
    async def get_api_metrics(self, request):
        return web.json_response({
            'data': [
                {
                    'api_name': 'User Management API',
                    'api_id': 'user-api-001',
                    'request_count': random.randint(100, 1000),
                    'avg_response_time': round(random.uniform(50, 300), 2),
                    'error_rate': round(random.uniform(0.5, 5.0), 2),
                    'success_rate': round(100 - random.uniform(0.5, 5.0), 2)
                },
                {
                    'api_name': 'Order Processing API',
                    'api_id': 'order-api-002', 
                    'request_count': random.randint(50, 800),
                    'avg_response_time': round(random.uniform(100, 400), 2),
                    'error_rate': round(random.uniform(1.0, 8.0), 2),
                    'success_rate': round(100 - random.uniform(1.0, 8.0), 2)
                }
            ]
        })

async def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='HULFT API Gateway Mock Server')
    parser.add_argument('--port', type=int, default=8443, help='Server port')
    parser.add_argument('--log-level', default='INFO', help='Log level')
    args = parser.parse_args()
    
    server = HULFTMockServer(args.port)
    runner = web.AppRunner(server.app)
    await runner.setup()
    
    site = web.TCPSite(runner, '0.0.0.0', args.port)
    await site.start()
    
    print(f"🚀 HULFT Mock Server started on port {args.port}")
    print(f"📊 Health: http://localhost:{args.port}/api/v1/health")
    print(f"🔐 Login: admin / admin123")
    print("🛑 Press Ctrl+C to stop")
    
    try:
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        print("\n👋 Server stopping...")
    finally:
        await runner.cleanup()

if __name__ == "__main__":
    asyncio.run(main())
