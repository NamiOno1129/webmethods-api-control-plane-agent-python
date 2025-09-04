"""
webMethods API Control Plane - Instance ID 確認スクリプト
"""

import asyncio
import aiohttp
import json
import ssl
import argparse

async def check_instance_info(control_plane_url: str, username: str, password: str, 
                             instance_id: str = None, verify_ssl: bool = True):
    """Instance情報を確認"""
    
    # SSL設定
    connector = None
    if not verify_ssl:
        ssl_context = ssl.create_default_context()
        ssl_context.check_hostname = False
        ssl_context.verify_mode = ssl.CERT_NONE
        connector = aiohttp.TCPConnector(ssl=ssl_context)
    
    async with aiohttp.ClientSession(
        connector=connector, 
        timeout=aiohttp.ClientTimeout(total=30)
    ) as session:
        
        # 認証テスト
        auth_url = f"{control_plane_url.rstrip('/')}/api/engine/v1/login"
        auth_data = {'username': username, 'password': password}
        
        if instance_id:
            auth_data['instanceId'] = instance_id  # tenantId から instanceId に変更
        
        print(f"🔐 認証テスト: {auth_url}")
        print(f"   Username: {username}")
        if instance_id:
            print(f"   Instance ID: {instance_id}")
        else:
            print("   Instance ID: (未設定)")
        print()
        
        try:
            async with session.post(auth_url, json=auth_data) as response:
                print(f"認証レスポンス: {response.status}")
                
                if response.status == 200:
                    data = await response.json()
                    print("✅ 認証成功!")
                    print(f"   Token: {data.get('token', 'N/A')[:20]}...")
                    
                    # ユーザー情報表示
                    if 'user' in data:
                        user_info = data['user']
                        print(f"\n👤 ユーザー情報:")
                        print(f"   ユーザー名: {user_info.get('username', 'N/A')}")
                        print(f"   表示名: {user_info.get('displayName', 'N/A')}")
                        print(f"   インスタンスID: {user_info.get('instanceId', 'N/A')}")
                        print(f"   ロール: {user_info.get('roles', 'N/A')}")
                    
                    # 追加情報取得
                    token = data.get('token')
                    if token:
                        await get_system_info(session, control_plane_url, token)
                    
                    return True
                    
                elif response.status == 401:
                    error_data = await response.json()
                    print("❌ 認証失敗 (401 Unauthorized)")
                    print(f"   エラー詳細: {error_data}")
                    
                    print("\n💡 Instance ID関連の対処法:")
                    if instance_id:
                        print("   1. Instance ID が間違っている可能性があります")
                        print("   2. ユーザーがそのインスタンスに属していません")
                        print("   3. Instance ID なしで試してみてください")
                        print("   4. 管理者にInstance ID を確認してください")
                    else:
                        print("   1. ユーザー名・パスワードを確認してください")
                        print("   2. マルチインスタンス環境の場合、Instance ID が必要です")
                        print("   3. Software AG Cloud環境では通常Instance ID が必要です")
                    
                    return False
                    
                else:
                    error_text = await response.text()
                    print(f"❌ 認証エラー: {response.status}")
                    print(f"   レスポンス: {error_text}")
                    return False
                    
        except Exception as e:
            print(f"❌ 接続エラー: {e}")
            print("\n💡 対処法:")
            print("   1. Control Plane URLを確認してください")
            print("   2. ネットワーク接続を確認してください")
            print("   3. SSL設定を確認してください")
            return False

async def get_system_info(session, control_plane_url: str, token: str):
    """システム情報取得"""
    try:
        headers = {'Authorization': f'Bearer {token}'}
        
        # システム情報取得
        system_url = f"{control_plane_url.rstrip('/')}/api/engine/v1/system/info"
        async with session.get(system_url, headers=headers) as response:
            if response.status == 200:
                system_data = await response.json()
                print(f"\n🖥️  システム情報:")
                print(f"   製品: {system_data.get('productName', 'N/A')}")
                print(f"   バージョン: {system_data.get('version', 'N/A')}")
                print(f"   ビルド: {system_data.get('buildNumber', 'N/A')}")
                print(f"   環境: {system_data.get('environment', 'N/A')}")
                
    except Exception as e:
        print(f"⚠️  システム情報取得エラー: {e}")

async def main():
    parser = argparse.ArgumentParser(description='webMethods API Control Plane Instance ID Check')
    parser.add_argument('--control-plane-url', required=True, help='API Control Plane URL')
    parser.add_argument('--username', required=True, help='Username')
    parser.add_argument('--password', required=True, help='Password')
    parser.add_argument('--instance-id', help='Instance ID (optional)')
    parser.add_argument('--verify-ssl', action='store_true', help='Verify SSL certificates')
    
    args = parser.parse_args()
    
    print("🔍 webMethods API Control Plane - Instance ID 確認")
    print("=" * 55)
    print()
    
    success = await check_instance_info(
        control_plane_url=args.control_plane_url,
        username=args.username,
        password=args.password,
        instance_id=args.instance_id,
        verify_ssl=args.verify_ssl
    )
    
    if success:
        print(f"\n✅ 接続確認完了!")
        print(f"\n📋 次のステップ:")
        print(f"1. Runtime Type を登録してください")
        print(f"2. Agent を起動してください")
    else:
        print(f"\n❌ 接続に失敗しました")
        print(f"Instance ID と認証情報を確認してください")
        return False

if __name__ == "__main__":
    success = asyncio.run(main())
    if not success:
        exit(1)
