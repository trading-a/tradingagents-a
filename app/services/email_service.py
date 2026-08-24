"""邮件发送服务 - 使用标准库 smtplib，用于找回密码验证码

支持通过 SOCKS5 代理发信（本地网络无法直连 SMTP 服务器时）。代理仅作用于本次
SMTP 连接（重写 smtplib 的 _get_socket），不对进程内其他网络连接做全局改动。
"""

import asyncio
import smtplib
from email.mime.text import MIMEText
from email.header import Header
from email.utils import formataddr

from app.core.config import settings

try:
    from tradingagents.utils.logging_manager import get_logger
except ImportError:
    import logging

    def get_logger(name: str) -> logging.Logger:
        return logging.getLogger(name)

logger = get_logger('email_service')


class EmailNotConfiguredError(RuntimeError):
    """SMTP 未配置时抛出"""


class EmailProxyError(RuntimeError):
    """SMTP 代理已启用但依赖缺失或配置无效时抛出"""


def _proxy_config() -> dict | None:
    """从 settings 读取 SOCKS5 代理配置；未启用或未配置返回 None"""
    if not settings.SMTP_PROXY_ENABLED:
        return None
    if not settings.SMTP_PROXY_HOST:
        raise EmailProxyError("已启用 SMTP 代理但未配置 SMTP_PROXY_HOST")
    return {
        "host": settings.SMTP_PROXY_HOST,
        "port": settings.SMTP_PROXY_PORT,
        "username": settings.SMTP_PROXY_USERNAME or None,
        "password": settings.SMTP_PROXY_PASSWORD or None,
    }


def _connect_via_socks(host: str, port: int, timeout: int, proxy: dict):
    """通过 SOCKS5 代理建立到 (host, port) 的原始 socket"""
    try:
        import socks  # PySocks
    except ImportError as e:
        raise EmailProxyError(
            "已启用 SMTP 代理但未安装 PySocks，请执行 `pip install PySocks`"
        ) from e
    return socks.create_connection(
        (host, port),
        timeout=timeout,
        proxy_type=socks.SOCKS5,
        proxy_addr=proxy["host"],
        proxy_port=proxy["port"],
        proxy_username=proxy["username"],
        proxy_password=proxy["password"],
    )


class _ProxiedSMTP(smtplib.SMTP):
    """STARTTLS 场景：通过 SOCKS5 代理连接后再走明文/STARTTLS"""

    def __init__(self, *args, proxy: dict, **kwargs):
        self._proxy = proxy
        super().__init__(*args, **kwargs)

    def _get_socket(self, host, port, timeout):
        return _connect_via_socks(host, port, timeout, self._proxy)


class _ProxiedSMTP_SSL(smtplib.SMTP_SSL):
    """SSL 场景：通过 SOCKS5 代理连接后用 SSL 上下文包裹"""

    def __init__(self, *args, proxy: dict, **kwargs):
        self._proxy = proxy
        super().__init__(*args, **kwargs)

    def _get_socket(self, host, port, timeout):
        sock = _connect_via_socks(host, port, timeout, self._proxy)
        return self.context.wrap_socket(sock, server_hostname=self._host)


def _create_server(host: str, port: int, use_ssl: bool, timeout: int, proxy: dict | None):
    """按 SSL/代理配置构造 SMTP 连接对象"""
    if use_ssl:
        if proxy:
            return _ProxiedSMTP_SSL(host, port, timeout=timeout, proxy=proxy)
        return smtplib.SMTP_SSL(host, port, timeout=timeout)
    if proxy:
        return _ProxiedSMTP(host, port, timeout=timeout, proxy=proxy)
    return smtplib.SMTP(host, port, timeout=timeout)


def _build_reset_message(to_email: str, code: str, from_addr: str) -> MIMEText:
    body = (
        "您好，\n\n"
        "您正在重置 TradingAgents-A 账户密码。\n"
        f"您的验证码是：{code}\n"
        "该验证码 10 分钟内有效，请勿泄露给他人。\n\n"
        "若非本人操作，请忽略此邮件。"
    )
    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = Header("TradingAgents-A 密码重置验证码", "utf-8")
    msg["From"] = formataddr((str(Header("TradingAgents-A", "utf-8")), from_addr))
    msg["To"] = to_email
    return msg


def _send_email_sync(to_email: str, code: str) -> None:
    """同步发送（在线程池中调用），便于直接单测"""
    if not settings.SMTP_HOST or not settings.SMTP_USER or not settings.SMTP_PASSWORD:
        raise EmailNotConfiguredError("SMTP 未配置")

    from_addr = settings.SMTP_FROM or settings.SMTP_USER
    msg = _build_reset_message(to_email, code, from_addr)

    proxy = _proxy_config()
    if proxy:
        logger.info(f"通过 SOCKS5 代理 {proxy['host']}:{proxy['port']} 发送邮件")
    server = _create_server(
        settings.SMTP_HOST, settings.SMTP_PORT, settings.SMTP_USE_SSL, 15, proxy
    )
    try:
        if not settings.SMTP_USE_SSL:
            server.starttls()
        server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
        server.sendmail(from_addr, [to_email], msg.as_string())
        logger.info(f"密码重置验证码已发送: {to_email}")
    finally:
        try:
            server.quit()
        except Exception:
            pass


async def send_reset_code(to_email: str, code: str) -> None:
    """异步包装：在线程池执行同步 SMTP 发送，避免阻塞事件循环"""
    await asyncio.to_thread(_send_email_sync, to_email, code)
