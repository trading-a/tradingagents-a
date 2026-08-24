"""IP地址归属地解析器 — 基于 ip2region v3.x xdb"""
import logging
from pathlib import Path
from fastapi import Request

logger = logging.getLogger("webapi")


class IPResolver:
    """IP 归属地解析器（单例，启动时加载 xdb 文件到文件句柄）"""

    _instance = None

    def __init__(self, xdb_path: str = None):
        if xdb_path is None:
            xdb_path = str(Path(__file__).parent.parent.parent / "data" / "ip2region.xdb")
        try:
            from ip2region import searcher
            from ip2region.util import IPv4

            self._searcher = searcher.new_with_file_only(IPv4, xdb_path)
            logger.info(f"IP解析器初始化成功: {xdb_path}")
        except FileNotFoundError:
            logger.warning(f"ip2region xdb 文件未找到: {xdb_path}，IP 归属地将返回 '未知'")
            self._searcher = None
        except Exception as e:
            logger.error(f"IP解析器初始化失败: {e}")
            self._searcher = None

    def resolve(self, ip: str) -> dict:
        """解析 IP 地址，返回归属地信息"""
        if not ip:
            return {"country": "未知", "province": "", "city": "", "isp": ""}

        # 内网/IPv6本地/特殊IP段先判断
        if self._is_private_ip(ip):
            return {"country": "内网", "province": "", "city": "", "isp": ""}

        if ip in ("unknown", "localhost"):
            return {"country": "未知", "province": "", "city": "", "isp": ""}

        if self._searcher is None:
            return {"country": "未知", "province": "", "city": "", "isp": ""}

        try:
            result = self._searcher.search(ip)
            if result:
                parts = result.split("|")
                return {
                    "country": parts[0] if len(parts) > 0 and parts[0] else "未知",
                    "province": parts[2] if len(parts) > 2 and parts[2] else "",
                    "city": parts[3] if len(parts) > 3 and parts[3] else "",
                    "isp": parts[4] if len(parts) > 4 and parts[4] else "",
                }
        except Exception as e:
            logger.warning(f"IP解析异常 {ip}: {e}")

        return {"country": "未知", "province": "", "city": "", "isp": ""}

    @staticmethod
    def _is_private_ip(ip: str) -> bool:
        """判断是否为内网IP"""
        if ip.startswith("10.") or ip.startswith("192.168."):
            return True
        if ip.startswith("172."):
            try:
                second = int(ip.split(".")[1])
                if 16 <= second <= 31:
                    return True
            except (IndexError, ValueError):
                pass
        if ip.startswith("127.") or ip == "::1" or ip == "0.0.0.0":
            return True
        return False

    @staticmethod
    def get_instance() -> "IPResolver":
        if IPResolver._instance is None:
            IPResolver._instance = IPResolver()
        return IPResolver._instance


# 便捷函数
def get_ip_region(ip: str) -> dict:
    return IPResolver.get_instance().resolve(ip)


def get_client_ip(request: Request) -> str:
    """从请求中获取客户端真实 IP"""
    forwarded_for = request.headers.get("x-forwarded-for")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    real_ip = request.headers.get("x-real-ip")
    if real_ip:
        return real_ip.strip()
    if request.client:
        return request.client.host
    return "unknown"
