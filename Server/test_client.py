# test_client.py
import requests
import json
import time
import sys


class UnityServerTester:
    """Unity 服务器测试客户端"""

    def __init__(self, base_url="http://localhost:5000"):
        self.base_url = base_url
        self.session = requests.Session()
        self.current_token = None
        self.current_user = None

    def print_section(self, title):
        """打印章节标题"""
        print(f"\n{'=' * 60}")
        print(f" {title} ")
        print(f"{'=' * 60}")

    def print_response(self, response, operation):
        """格式化打印响应"""
        print(f"\n[{operation}]")
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            print("✓ SUCCESS")
        else:
            print("✗ FAILED")

        try:
            data = response.json()
            print("Response:")
            print(json.dumps(data, indent=2, ensure_ascii=False))
            return data
        except:
            print(f"Raw response: {response.text}")
            return None

    def test_health(self):
        """测试健康检查"""
        self.print_section("HEALTH CHECK")
        response = self.session.get(f"{self.base_url}/api/health")
        return self.print_response(response, "Health Check")

    def test_register(self, username, password):
        """测试用户注册"""
        self.print_section("USER REGISTRATION")
        data = {
            "username": username,
            "password": password
        }
        response = self.session.post(f"{self.base_url}/api/register", json=data)
        result = self.print_response(response, f"Register User: {username}")
        return response.status_code == 201

    def test_login(self, username, password):
        """测试用户登录"""
        self.print_section("USER LOGIN")
        data = {
            "username": username,
            "password": password
        }
        response = self.session.post(f"{self.base_url}/api/login", json=data)
        result = self.print_response(response, f"Login: {username}")

        if result and result.get("Success"):
            self.current_token = result.get("SessionToken")
            self.current_user = username
            print(f"✓ Token acquired: {self.current_token[:30]}...")
            return True
        return False

    def test_validate_token(self):
        """测试 Token 验证"""
        if not self.current_token:
            print("No token available")
            return False

        self.print_section("TOKEN VALIDATION")
        headers = {"Authorization": f"Bearer {self.current_token}"}
        response = self.session.post(f"{self.base_url}/api/validate", headers=headers)
        result = self.print_response(response, "Validate Token")
        return result and result.get("Success")

    def test_get_profile(self):
        """测试获取用户资料"""
        if not self.current_token:
            print("No token available")
            return False

        self.print_section("GET USER PROFILE")
        headers = {"Authorization": f"Bearer {self.current_token}"}
        response = self.session.get(f"{self.base_url}/api/user/profile", headers=headers)
        return self.print_response(response, "Get Profile")

    def test_update_user_data(self, user_data):
        """测试更新用户数据"""
        if not self.current_token:
            print("No token available")
            return False

        self.print_section("UPDATE USER DATA")
        headers = {"Authorization": f"Bearer {self.current_token}"}
        data = {"UserData": user_data}
        response = self.session.post(f"{self.base_url}/api/user/update", json=data, headers=headers)
        result = self.print_response(response, "Update User Data")
        return result and result.get("Success")

    def test_get_user_by_id(self, user_id):
        """测试通过ID获取用户"""
        self.print_section("GET USER BY ID")
        response = self.session.get(f"{self.base_url}/api/user/{user_id}")
        return self.print_response(response, f"Get User {user_id}")

    def test_server_stats(self):
        """测试服务器统计"""
        self.print_section("SERVER STATISTICS")
        response = self.session.get(f"{self.base_url}/api/stats")
        return self.print_response(response, "Server Stats")

    def test_list_users(self):
        """测试用户列表"""
        self.print_section("LIST ALL USERS")
        response = self.session.get(f"{self.base_url}/api/users")
        return self.print_response(response, "List Users")

    def run_comprehensive_test(self):
        """运行全面测试"""
        print("🚀 STARTING COMPREHENSIVE SERVER TESTS")
        print("=" * 60)

        all_tests_passed = True

        # 1. 健康检查
        if not self.test_health():
            print("❌ Health check failed!")
            return False

        # 2. 注册新用户
        test_username = f"test_{int(time.time())}"
        test_password = "TestPassword123!"

        if not self.test_register(test_username, test_password):
            print("❌ User registration failed!")
            all_tests_passed = False

        # 3. 用户登录
        if not self.test_login(test_username, test_password):
            print("❌ User login failed!")
            all_tests_passed = False

        # 4. Token 验证
        if not self.test_validate_token():
            print("❌ Token validation failed!")
            all_tests_passed = False

        # 5. 获取用户资料
        if not self.test_get_profile():
            print("❌ Get profile failed!")
            all_tests_passed = False

        # 6. 更新用户数据
        user_data = {
            "Username": test_username,
            "DisplayName": "Test Player",
            "Level": 10,
            "Experience": 1500,
            "LastLoginTime": datetime.datetime.utcnow().isoformat() + "Z"
        }
        if not self.test_update_user_data(user_data):
            print("❌ Update user data failed!")
            all_tests_passed = False

        # 7. 获取用户资料（验证更新）
        if not self.test_get_profile():
            print("❌ Get profile after update failed!")
            all_tests_passed = False

        # 8. 服务器统计
        if not self.test_server_stats():
            print("❌ Server stats failed!")
            all_tests_passed = False

        # 9. 用户列表
        if not self.test_list_users():
            print("❌ List users failed!")
            all_tests_passed = False

        # 测试默认用户
        print("\n" + "=" * 60)
        print("TESTING DEFAULT USERS")
        print("=" * 60)

        default_users = [
            ("testuser", "testpass"),
            ("admin", "admin123")
        ]

        for username, password in default_users:
            if self.test_login(username, password):
                print(f"✓ Default user '{username}' login successful")
                self.test_get_profile()
            else:
                print(f"❌ Default user '{username}' login failed")
                all_tests_passed = False

        # 最终结果
        print("\n" + "=" * 60)
        if all_tests_passed:
            print("🎉 ALL TESTS PASSED! Server is working correctly.")
        else:
            print("💥 SOME TESTS FAILED! Check the server configuration.")
        print("=" * 60)

        return all_tests_passed


def main():
    """主函数"""
    if len(sys.argv) > 1:
        base_url = sys.argv[1]
    else:
        base_url = "http://localhost:5000"

    tester = UnityServerTester(base_url)

    try:
        success = tester.run_comprehensive_test()
        sys.exit(0 if success else 1)
    except requests.exceptions.ConnectionError:
        print(f"❌ Cannot connect to server at {base_url}")
        print("Make sure the server is running!")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nTest interrupted by user")
        sys.exit(1)


if __name__ == "__main__":
    import datetime  # 为测试脚本添加导入

    main()