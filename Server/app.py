# app.py
from flask import Flask, request, jsonify
from flask_cors import CORS
import jwt
import datetime
import hashlib
import json
import os
import uuid
from typing import Dict, Any, Optional

# ============================
# 服务器配置
# ============================
SECRET_KEY = "your_very_secret_key_change_this_in_production"
USERS_FILE = "users.json"
TOKEN_EXPIRATION_HOURS = 24
SERVER_HOST = "0.0.0.0"
SERVER_PORT = 5000
DEBUG_MODE = True

app = Flask(__name__)
CORS(app)  # 启用 CORS 支持所有跨域请求


# ============================
# 数据模型
# ============================
class UserData:
    """用户数据模型，与 Unity 客户端兼容"""

    def __init__(self, username: str, last_login_time: Optional[datetime.datetime] = None):
        self.Username = username
        self.LastLoginTime = last_login_time or datetime.datetime.utcnow()
        self.DisplayName = username
        self.Level = 1
        self.Experience = 0
        self.CreatedTime = datetime.datetime.utcnow()

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式，用于 JSON 序列化"""
        return {
            "Username": self.Username,
            "LastLoginTime": self.LastLoginTime.isoformat() + "Z",
            "DisplayName": self.DisplayName,
            "Level": self.Level,
            "Experience": self.Experience,
            "CreatedTime": self.CreatedTime.isoformat() + "Z"
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]):
        """从字典创建 UserData 对象"""
        user_data = cls(data["Username"])
        if "LastLoginTime" in data:
            user_data.LastLoginTime = datetime.datetime.fromisoformat(
                data["LastLoginTime"].replace('Z', '')
            )
        if "DisplayName" in data:
            user_data.DisplayName = data["DisplayName"]
        if "Level" in data:
            user_data.Level = data["Level"]
        if "Experience" in data:
            user_data.Experience = data["Experience"]
        if "CreatedTime" in data:
            user_data.CreatedTime = datetime.datetime.fromisoformat(
                data["CreatedTime"].replace('Z', '')
            )
        return user_data


# ============================
# 数据存储管理
# ============================
class UserStorage:
    """用户数据存储管理类"""

    @staticmethod
    def load_users() -> Dict[str, Dict]:
        """从文件加载用户数据"""
        if os.path.exists(USERS_FILE):
            try:
                with open(USERS_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                print(f"Warning: Failed to load users file: {e}")
                return {}
        return {}

    @staticmethod
    def save_users(users: Dict[str, Dict]):
        """将用户数据保存到文件"""
        try:
            with open(USERS_FILE, 'w', encoding='utf-8') as f:
                json.dump(users, f, indent=2, ensure_ascii=False)
        except IOError as e:
            print(f"Error: Failed to save users file: {e}")
            raise

    @staticmethod
    def create_user(username: str, password_hash: str) -> Dict[str, Any]:
        """创建新用户数据结构"""
        return {
            'password_hash': password_hash,
            'user_id': str(uuid.uuid4()),
            'last_login': datetime.datetime.utcnow().isoformat() + "Z",
            'created_time': datetime.datetime.utcnow().isoformat() + "Z",
            'user_data': UserData(username).to_dict()
        }

    @staticmethod
    def update_user_login(user_info: Dict[str, Any]):
        """更新用户登录时间"""
        user_info['last_login'] = datetime.datetime.utcnow().isoformat() + "Z"
        if 'user_data' in user_info:
            user_info['user_data']['LastLoginTime'] = user_info['last_login']


# ============================
# 认证工具
# ============================
class AuthManager:
    """认证管理类"""

    @staticmethod
    def hash_password(password: str) -> str:
        """使用 SHA256 哈希密码"""
        return hashlib.sha256((password + SECRET_KEY).encode()).hexdigest()

    @staticmethod
    def generate_token(user_id: str, username: str) -> str:
        """生成 JWT Token"""
        payload = {
            'user_id': user_id,
            'username': username,
            'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=TOKEN_EXPIRATION_HOURS),
            'iat': datetime.datetime.utcnow()
        }
        return jwt.encode(payload, SECRET_KEY, algorithm='HS256')

    @staticmethod
    def verify_token(token: str) -> Optional[Dict[str, Any]]:
        """验证 JWT Token"""
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
            return payload
        except jwt.ExpiredSignatureError:
            return None  # Token 已过期
        except jwt.InvalidTokenError:
            return None  # Token 无效

    @staticmethod
    def get_token_from_header() -> Optional[str]:
        """从请求头中提取 Token"""
        auth_header = request.headers.get('Authorization')
        if auth_header and auth_header.startswith("Bearer "):
            return auth_header.split(" ")[1]
        return None


# ============================
# 响应工具
# ============================
class ResponseBuilder:
    """响应构建工具类"""

    @staticmethod
    def create_base_response(message_type: str = "BaseResponse") -> Dict[str, Any]:
        """创建基础响应结构"""
        return {
            "Success": True,
            "ErrorMessage": None,
            "RequestId": str(uuid.uuid4()),
            "MessageType": message_type,
            "Timestamp": int(datetime.datetime.utcnow().timestamp() * 1000),
            "StatusCode": 200
        }

    @staticmethod
    def create_success_response(data: Dict[str, Any] = None, message_type: str = "SuccessResponse") -> Dict[str, Any]:
        """创建成功响应"""
        response = ResponseBuilder.create_base_response(message_type)
        if data:
            response.update(data)
        return response

    @staticmethod
    def create_error_response(error_message: str, status_code: int = 400, message_type: str = "ErrorResponse") -> tuple:
        """创建错误响应"""
        response = ResponseBuilder.create_base_response(message_type)
        response.update({
            "Success": False,
            "ErrorMessage": error_message,
            "StatusCode": status_code
        })
        return jsonify(response), status_code

    @staticmethod
    def validate_json_request():
        """验证 JSON 请求"""
        if not request.is_json:
            return False, "Content-Type must be application/json"

        try:
            request.get_json()
        except Exception as e:
            return False, f"Invalid JSON: {str(e)}"

        return True, ""


# ============================
# API 路由
# ============================

@app.route('/api/health', methods=['GET'])
def health_check():
    """健康检查端点"""
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
        "version": "1.0.0",
        "server_time": datetime.datetime.utcnow().isoformat() + "Z"
    }), 200


@app.route('/api/register', methods=['POST'])
def register():
    """用户注册"""
    # 验证请求
    is_valid, error_msg = ResponseBuilder.validate_json_request()
    if not is_valid:
        return ResponseBuilder.create_error_response(error_msg, 400)

    data = request.get_json()
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()

    # 验证输入
    if not username or not password:
        return ResponseBuilder.create_error_response("Username and password are required.", 400)

    if len(username) < 3:
        return ResponseBuilder.create_error_response("Username must be at least 3 characters long.", 400)

    if len(password) < 6:
        return ResponseBuilder.create_error_response("Password must be at least 6 characters long.", 400)

    users_db = UserStorage.load_users()

    # 检查用户是否已存在
    if username in users_db:
        return ResponseBuilder.create_error_response("Username already exists.", 400)

    try:
        # 创建新用户
        hashed_pw = AuthManager.hash_password(password)
        users_db[username] = UserStorage.create_user(username, hashed_pw)
        UserStorage.save_users(users_db)

        return jsonify(ResponseBuilder.create_success_response({
            "message": "User registered successfully.",
            "username": username
        }, "RegisterResponse")), 201

    except Exception as e:
        return ResponseBuilder.create_error_response(f"Registration failed: {str(e)}", 500)


@app.route('/api/login', methods=['POST'])
def login():
    """用户登录 - 与 Unity 客户端完全兼容"""
    # 验证请求
    is_valid, error_msg = ResponseBuilder.validate_json_request()
    if not is_valid:
        return ResponseBuilder.create_error_response(error_msg, 400)

    data = request.get_json()
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()

    # 验证输入
    if not username or not password:
        return ResponseBuilder.create_error_response("Username and password are required.", 400)

    users_db = UserStorage.load_users()
    user_info = users_db.get(username)

    # 验证用户和密码
    if not user_info or user_info['password_hash'] != AuthManager.hash_password(password):
        return ResponseBuilder.create_error_response("Invalid username or password.", 401)

    try:
        # 更新最后登录时间
        UserStorage.update_user_login(user_info)
        users_db[username] = user_info
        UserStorage.save_users(users_db)

        # 生成 Token
        token = AuthManager.generate_token(user_info['user_id'], username)
        token_expiry = datetime.datetime.utcnow() + datetime.timedelta(hours=TOKEN_EXPIRATION_HOURS)

        # 获取用户数据
        user_data_dict = user_info.get('user_data', {})
        user_data = UserData.from_dict(user_data_dict) if user_data_dict else UserData(username)

        return jsonify(ResponseBuilder.create_success_response({
            "UserId": user_info['user_id'],
            "UserName": username,
            "SessionToken": token,
            "TokenExpiry": token_expiry.isoformat() + "Z",
            "UserData": user_data.to_dict()
        }, "LoginResponse")), 200

    except Exception as e:
        return ResponseBuilder.create_error_response(f"Login failed: {str(e)}", 500)


@app.route('/api/user/update', methods=['POST', 'PUT'])
def update_user_data():
    """更新用户数据 - 与 Unity 客户端兼容"""
    # 验证请求
    is_valid, error_msg = ResponseBuilder.validate_json_request()
    if not is_valid:
        return ResponseBuilder.create_error_response(error_msg, 400)

    # 验证 Token
    token = AuthManager.get_token_from_header()
    if not token:
        return ResponseBuilder.create_error_response("Missing Authorization header.", 401)

    payload = AuthManager.verify_token(token)
    if not payload:
        return ResponseBuilder.create_error_response("Invalid or expired token.", 401)

    data = request.get_json()
    user_data = data.get('UserData')

    if not user_data:
        return ResponseBuilder.create_error_response("UserData is required.", 400)

    username = payload.get('username')
    users_db = UserStorage.load_users()

    if username not in users_db:
        return ResponseBuilder.create_error_response("User not found.", 404)

    try:
        # 更新用户数据
        current_user_data = users_db[username].get('user_data', {})

        # 合并数据，保留未提供的字段
        for key, value in user_data.items():
            if value is not None:  # 只更新非空值
                current_user_data[key] = value

        users_db[username]['user_data'] = current_user_data
        UserStorage.save_users(users_db)

        return jsonify(ResponseBuilder.create_success_response({
            "UpdatedUserData": current_user_data
        }, "UpdateUserDataResponse")), 200

    except Exception as e:
        return ResponseBuilder.create_error_response(f"Update failed: {str(e)}", 500)


@app.route('/api/user/profile', methods=['GET'])
def get_user_profile():
    """获取用户完整资料"""
    # 验证 Token
    token = AuthManager.get_token_from_header()
    if not token:
        return ResponseBuilder.create_error_response("Missing Authorization header.", 401)

    payload = AuthManager.verify_token(token)
    if not payload:
        return ResponseBuilder.create_error_response("Invalid or expired token.", 401)

    username = payload['username']
    users_db = UserStorage.load_users()
    user_info = users_db.get(username, {})

    if not user_info:
        return ResponseBuilder.create_error_response("User not found.", 404)

    user_data = user_info.get('user_data', {})

    return jsonify(ResponseBuilder.create_success_response({
        "user_id": user_info.get('user_id'),
        "username": username,
        "last_login": user_info.get('last_login'),
        "created_time": user_info.get('created_time'),
        "profile_data": user_data
    }, "UserProfileResponse")), 200


@app.route('/api/user/<user_id>', methods=['GET'])
def get_user_by_id(user_id):
    """根据用户ID获取用户信息（公开信息）"""
    users_db = UserStorage.load_users()

    # 查找用户
    user_info = None
    for username, info in users_db.items():
        if info.get('user_id') == user_id:
            user_info = info
            break

    if not user_info:
        return ResponseBuilder.create_error_response("User not found.", 404)

    user_data = user_info.get('user_data', {})
    public_data = {
        "user_id": user_id,
        "username": next(username for username, info in users_db.items() if info.get('user_id') == user_id),
        "display_name": user_data.get('DisplayName', ''),
        "level": user_data.get('Level', 1),
        "created_time": user_info.get('created_time')
    }

    return jsonify(ResponseBuilder.create_success_response({
        "user_data": public_data
    }, "GetUserResponse")), 200


@app.route('/api/validate', methods=['POST', 'GET'])
def validate_token():
    """验证 Token 有效性"""
    token = AuthManager.get_token_from_header()
    if not token:
        return ResponseBuilder.create_error_response("Missing Authorization header.", 401)

    payload = AuthManager.verify_token(token)
    if not payload:
        return ResponseBuilder.create_error_response("Invalid or expired token.", 401)

    return jsonify(ResponseBuilder.create_success_response({
        "user_id": payload['user_id'],
        "username": payload['username'],
        "expires_at": datetime.datetime.fromtimestamp(payload['exp']).isoformat() + "Z",
        "message": "Token is valid."
    }, "ValidateTokenResponse")), 200


@app.route('/api/users', methods=['GET'])
def list_users():
    """获取用户列表（仅用于测试）"""
    users_db = UserStorage.load_users()
    user_list = []

    for username, info in users_db.items():
        user_list.append({
            "username": username,
            "user_id": info.get('user_id'),
            "last_login": info.get('last_login'),
            "created_time": info.get('created_time')
        })

    return jsonify(ResponseBuilder.create_success_response({
        "users": user_list,
        "total_count": len(user_list)
    }, "UserListResponse")), 200


@app.route('/api/stats', methods=['GET'])
def server_stats():
    """服务器统计信息"""
    users_db = UserStorage.load_users()

    # 计算活跃用户（最近24小时内登录的）
    active_threshold = datetime.datetime.utcnow() - datetime.timedelta(hours=24)
    active_users = 0

    for user_info in users_db.values():
        last_login_str = user_info.get('last_login', '').replace('Z', '')
        if last_login_str:
            try:
                last_login = datetime.datetime.fromisoformat(last_login_str)
                if last_login > active_threshold:
                    active_users += 1
            except ValueError:
                continue

    return jsonify(ResponseBuilder.create_success_response({
        "total_users": len(users_db),
        "active_users": active_users,
        "server_uptime": "unknown",  # 在实际部署中可以添加启动时间跟踪
        "timestamp": datetime.datetime.utcnow().isoformat() + "Z"
    }, "ServerStatsResponse")), 200


# ============================
# 错误处理
# ============================

@app.errorhandler(404)
def not_found(error):
    return ResponseBuilder.create_error_response("Endpoint not found", 404)


@app.errorhandler(405)
def method_not_allowed(error):
    return ResponseBuilder.create_error_response("Method not allowed", 405)


@app.errorhandler(500)
def internal_error(error):
    return ResponseBuilder.create_error_response("Internal server error", 500)


@app.errorhandler(Exception)
def handle_exception(error):
    """全局异常处理"""
    print(f"Unhandled exception: {error}")
    return ResponseBuilder.create_error_response("An unexpected error occurred", 500)


# ============================
# 启动和初始化
# ============================

def initialize_server():
    """服务器初始化"""
    print("=" * 70)
    print("Flask Unity-Compatible Authentication Server")
    print("=" * 70)

    # 创建默认测试用户
    users_db = UserStorage.load_users()
    default_users = [
        ("testuser", "testpass"),
        ("admin", "admin123"),
        ("player1", "player123")
    ]

    created_users = []
    for username, password in default_users:
        if username not in users_db:
            hashed_pw = AuthManager.hash_password(password)
            users_db[username] = UserStorage.create_user(username, hashed_pw)
            created_users.append((username, password))

    if created_users:
        UserStorage.save_users(users_db)
        print("Created default test users:")
        for username, password in created_users:
            print(f"  Username: '{username}' | Password: '{password}'")

    print("\nAvailable API Endpoints:")
    endpoints = [
        ("GET    /api/health", "Health check"),
        ("POST   /api/register", "User registration"),
        ("POST   /api/login", "User login (Unity compatible)"),
        ("POST   /api/user/update", "Update user data (Unity compatible)"),
        ("GET    /api/user/profile", "Get user profile (requires token)"),
        ("GET    /api/user/<id>", "Get user by ID"),
        ("POST   /api/validate", "Validate token"),
        ("GET    /api/users", "List all users (testing)"),
        ("GET    /api/stats", "Server statistics")
    ]

    for endpoint, description in endpoints:
        print(f"  {endpoint:<25} - {description}")

    print(f"\nServer starting on http://{SERVER_HOST}:{SERVER_PORT}")
    print("Press CTRL+C to stop the server.")
    print("=" * 70)


if __name__ == '__main__':
    initialize_server()
    app.run(
        host=SERVER_HOST,
        port=SERVER_PORT,
        debug=DEBUG_MODE,
        threaded=True
    )