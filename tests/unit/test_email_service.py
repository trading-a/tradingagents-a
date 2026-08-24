from unittest.mock import patch, MagicMock
from email import message_from_string

import pytest

from app.services import email_service


def _configure(monkeypatch, use_ssl=True):
    monkeypatch.setattr(email_service.settings, "SMTP_HOST", "smtp.test.com")
    monkeypatch.setattr(email_service.settings, "SMTP_PORT", 465 if use_ssl else 587)
    monkeypatch.setattr(email_service.settings, "SMTP_USER", "u@test.com")
    monkeypatch.setattr(email_service.settings, "SMTP_PASSWORD", "pwd")
    monkeypatch.setattr(email_service.settings, "SMTP_FROM", "")
    monkeypatch.setattr(email_service.settings, "SMTP_USE_SSL", use_ssl)
    # 显式关闭代理，避免测试依赖 .env（保证 hermetic）
    monkeypatch.setattr(email_service.settings, "SMTP_PROXY_ENABLED", False)


def _enable_proxy(monkeypatch, host="127.0.0.1", port=1080, username="", password=""):
    monkeypatch.setattr(email_service.settings, "SMTP_PROXY_ENABLED", True)
    monkeypatch.setattr(email_service.settings, "SMTP_PROXY_HOST", host)
    monkeypatch.setattr(email_service.settings, "SMTP_PROXY_PORT", port)
    monkeypatch.setattr(email_service.settings, "SMTP_PROXY_USERNAME", username)
    monkeypatch.setattr(email_service.settings, "SMTP_PROXY_PASSWORD", password)


def _get_decoded_body(raw_message: str) -> str:
    msg = message_from_string(raw_message)
    charset = msg.get_content_charset() or "utf-8"
    return msg.get_payload(decode=True).decode(charset)


def test_send_email_sync_ssl_sends_code(monkeypatch):
    _configure(monkeypatch, use_ssl=True)
    fake_server = MagicMock()
    with patch.object(email_service.smtplib, "SMTP_SSL", return_value=fake_server) as ctor:
        email_service._send_email_sync("to@test.com", "123456")
    ctor.assert_called_once_with("smtp.test.com", 465, timeout=15)
    fake_server.login.assert_called_once_with("u@test.com", "pwd")
    sent_args = fake_server.sendmail.call_args[0]
    assert sent_args[0] == "u@test.com"
    assert sent_args[1] == ["to@test.com"]
    assert "123456" in _get_decoded_body(sent_args[2])
    fake_server.quit.assert_called_once()


def test_send_email_sync_starttls(monkeypatch):
    _configure(monkeypatch, use_ssl=False)
    fake_server = MagicMock()
    with patch.object(email_service.smtplib, "SMTP", return_value=fake_server) as ctor:
        email_service._send_email_sync("to@test.com", "654321")
    ctor.assert_called_once_with("smtp.test.com", 587, timeout=15)
    fake_server.starttls.assert_called_once()
    fake_server.login.assert_called_once_with("u@test.com", "pwd")
    sent_args = fake_server.sendmail.call_args[0]
    assert sent_args[0] == "u@test.com"
    assert sent_args[1] == ["to@test.com"]
    assert "654321" in _get_decoded_body(sent_args[2])
    fake_server.quit.assert_called_once()


def test_send_email_sync_raises_when_not_configured(monkeypatch):
    monkeypatch.setattr(email_service.settings, "SMTP_HOST", "")
    with pytest.raises(email_service.EmailNotConfiguredError):
        email_service._send_email_sync("to@test.com", "123456")


def test_proxy_config_disabled_returns_none(monkeypatch):
    monkeypatch.setattr(email_service.settings, "SMTP_PROXY_ENABLED", False)
    assert email_service._proxy_config() is None


def test_proxy_config_enabled_returns_dict(monkeypatch):
    _enable_proxy(monkeypatch, host="127.0.0.1", port=7890, username="u", password="p")
    cfg = email_service._proxy_config()
    assert cfg == {"host": "127.0.0.1", "port": 7890, "username": "u", "password": "p"}


def test_proxy_config_enabled_empty_credentials_become_none(monkeypatch):
    _enable_proxy(monkeypatch, host="127.0.0.1", port=1080, username="", password="")
    cfg = email_service._proxy_config()
    assert cfg["username"] is None and cfg["password"] is None


def test_proxy_config_enabled_without_host_raises(monkeypatch):
    monkeypatch.setattr(email_service.settings, "SMTP_PROXY_ENABLED", True)
    monkeypatch.setattr(email_service.settings, "SMTP_PROXY_HOST", "")
    with pytest.raises(email_service.EmailProxyError):
        email_service._proxy_config()


def test_send_email_sync_uses_proxy_when_enabled(monkeypatch):
    _configure(monkeypatch, use_ssl=True)
    _enable_proxy(monkeypatch, host="127.0.0.1", port=7890)
    fake_server = MagicMock()
    with patch.object(email_service, "_ProxiedSMTP_SSL", return_value=fake_server) as ctor:
        email_service._send_email_sync("to@test.com", "246810")
    # 走代理时应使用 _ProxiedSMTP_SSL，并把 proxy 配置传入
    assert ctor.call_count == 1
    kwargs = ctor.call_args.kwargs
    assert kwargs["proxy"] == {"host": "127.0.0.1", "port": 7890, "username": None, "password": None}
    fake_server.login.assert_called_once_with("u@test.com", "pwd")
    assert "246810" in _get_decoded_body(fake_server.sendmail.call_args[0][2])
    fake_server.quit.assert_called_once()


def test_connect_via_socks_passes_socks5_params(monkeypatch):
    proxy = {"host": "127.0.0.1", "port": 7890, "username": "user", "password": "pass"}
    fake_socket = MagicMock()
    fake_socks = MagicMock()
    fake_socks.SOCKS5 = "SOCKS5_CONST"
    fake_socks.create_connection.return_value = fake_socket
    with patch.dict("sys.modules", {"socks": fake_socks}):
        result = email_service._connect_via_socks("smtp.test.com", 465, 15, proxy)
    assert result is fake_socket
    kwargs = fake_socks.create_connection.call_args.kwargs
    assert kwargs["proxy_type"] == "SOCKS5_CONST"
    assert kwargs["proxy_addr"] == "127.0.0.1"
    assert kwargs["proxy_port"] == 7890
    assert kwargs["proxy_username"] == "user"
    assert kwargs["proxy_password"] == "pass"
    assert email_service._connect_via_socks.__name__ == "_connect_via_socks"
