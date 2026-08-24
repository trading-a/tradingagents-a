"""找回密码验证码服务 - 基于 Redis 存储与校验"""

import json
import secrets

from app.core.database import get_redis_client

try:
    from tradingagents.utils.logging_manager import get_logger
except ImportError:
    import logging

    def get_logger(name: str) -> logging.Logger:
        return logging.getLogger(name)

logger = get_logger('password_reset_service')

CODE_TTL_SECONDS = 600     # 验证码有效期 10 分钟
COOLDOWN_SECONDS = 60      # 重发冷却 60 秒
MAX_ATTEMPTS = 5           # 最大校验尝试次数


def _code_key(email: str) -> str:
    return f"pwdreset:code:{email}"


def _cooldown_key(email: str) -> str:
    return f"pwdreset:cooldown:{email}"


def generate_code() -> str:
    """生成 6 位数字验证码"""
    return f"{secrets.randbelow(1000000):06d}"


class PasswordResetService:
    """验证码生成/存储/校验"""

    @property
    def redis(self):
        return get_redis_client()

    async def is_in_cooldown(self, email: str) -> bool:
        return await self.redis.exists(_cooldown_key(email)) == 1

    async def store_code(self, email: str, code: str) -> None:
        payload = json.dumps({"code": code, "attempts": 0})
        await self.redis.setex(_code_key(email), CODE_TTL_SECONDS, payload)
        await self.redis.setex(_cooldown_key(email), COOLDOWN_SECONDS, "1")

    async def clear_code(self, email: str) -> None:
        """删除验证码键与冷却键，用于发送失败时回滚"""
        await self.redis.delete(_code_key(email))
        await self.redis.delete(_cooldown_key(email))

    async def verify_code(self, email: str, code: str) -> tuple[bool, str]:
        raw = await self.redis.get(_code_key(email))
        if not raw:
            return False, "验证码已过期或不存在，请重新获取"

        data = json.loads(raw)
        if data.get("attempts", 0) >= MAX_ATTEMPTS:
            await self.redis.delete(_code_key(email))
            return False, "验证失败次数过多，请重新获取验证码"

        if data.get("code") != code:
            data["attempts"] = data.get("attempts", 0) + 1
            ttl = await self.redis.ttl(_code_key(email))
            ttl = ttl if isinstance(ttl, int) and ttl > 0 else CODE_TTL_SECONDS
            await self.redis.setex(_code_key(email), ttl, json.dumps(data))
            return False, "验证码错误"

        await self.redis.delete(_code_key(email))
        await self.redis.delete(_cooldown_key(email))
        return True, "验证成功"


password_reset_service = PasswordResetService()
