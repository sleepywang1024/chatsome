import pytest
from datetime import datetime, timedelta
from app.utils import verify_password, get_password_hash, create_access_token, verify_token
from app.config import settings


def test_get_password_hash():
    """测试密码哈希生成功能"""
    # 测试不同密码生成不同哈希值
    password1 = "pwd123"
    password2 = "pwd456"

    hash1 = get_password_hash(password1)
    hash2 = get_password_hash(password2)

    # 确保哈希值不为空
    assert hash1 != ""
    assert hash2 != ""
    # 确保不同密码生成不同哈希值
    assert hash1 != hash2


def test_verify_password():
    """测试密码验证功能"""
    password = "pwd123"
    hashed_password = get_password_hash(password)

    # 测试正确密码验证
    assert verify_password(password, hashed_password) is True

    # 测试错误密码验证
    wrong_password = "pwd789"
    assert verify_password(wrong_password, hashed_password) is False

    # 测试空密码
    empty_password = ""
    hashed_empty = get_password_hash(empty_password)
    assert verify_password(empty_password, hashed_empty) is True
    assert verify_password("not_empty", hashed_empty) is False


def test_create_access_token():
    """测试生成访问令牌功能"""
    # 测试数据
    test_data = {"sub": "test_user", "id": 1}
    
    # 生成令牌
    token = create_access_token(test_data)
    
    # 确保令牌不为空
    assert token != ""
    # 确保令牌是字符串类型
    assert isinstance(token, str)


def test_verify_token():
    """测试验证令牌功能"""
    # 测试数据
    test_data = {"sub": "test_user", "id": 1}
    
    # 生成有效令牌
    valid_token = create_access_token(test_data)
    
    # 验证有效令牌
    payload = verify_token(valid_token)
    assert payload is not None
    assert payload["sub"] == test_data["sub"]
    assert payload["id"] == test_data["id"]
    assert "exp" in payload
    
    # 测试无效令牌
    invalid_token = "invalid_token_string"
    assert verify_token(invalid_token) is None


def test_verify_expired_token():
    """测试验证过期令牌功能"""
    # 临时修改过期时间为负数，模拟令牌过期
    original_expire_minutes = settings.ACCESS_TOKEN_EXPIRE_MINUTES
    settings.ACCESS_TOKEN_EXPIRE_MINUTES = -1  # 设置为负数，使令牌立即过期
    
    try:
        # 生成过期令牌
        test_data = {"sub": "test_user"}
        expired_token = create_access_token(test_data)
        
        # 验证过期令牌（应该返回 None）
        # 注意：由于 JWT 验证时会检查过期时间，所以这里应该返回 None
        # 但实际取决于 jose 库的实现，可能会抛出异常被捕获
        payload = verify_token(expired_token)
        assert payload is None

    finally:
        # 恢复原始过期时间
        settings.ACCESS_TOKEN_EXPIRE_MINUTES = original_expire_minutes


if __name__ == "__main__":
    pytest.main([__file__])