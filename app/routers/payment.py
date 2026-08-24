"""用户端支付 API — 渠道列表、套餐、创建订单、轮询状态、回调"""
import logging
from fastapi import APIRouter, Depends, HTTPException, Request, Query
from fastapi.responses import Response

from app.routers.auth_db import get_current_user
from app.payment.channel_config_service import channel_config_service
from app.payment.package_service import package_service
from app.payment.order_service import order_service
from app.payment.base import PaymentError
from app.payment.registry import payment_registry

router = APIRouter(prefix="/api/payment", tags=["payment"])
logger = logging.getLogger("webapi")


# ── 用户端（需登录）──


@router.get("/channels")
async def list_channels(user: dict = Depends(get_current_user)):
    """启用渠道列表（按 priority 降序，不含凭据）"""
    channels = channel_config_service.list_enabled()
    return {"success": True, "data": channels, "message": ""}


@router.get("/packages")
async def list_packages(user: dict = Depends(get_current_user)):
    """启用套餐列表（按 sort_order）"""
    packages = package_service.list_enabled()
    return {"success": True, "data": packages, "message": ""}


@router.post("/orders")
async def create_order(data: dict, request: Request, user: dict = Depends(get_current_user)):
    """创建支付订单 {package_id, channel_key, scan_type} → {order_no, qr_content, expired_at}"""
    package_id = data.get("package_id", "")
    channel_key = data.get("channel_key", "")
    scan_type = data.get("scan_type")  # 扫码支付：1=微信 2=支付宝，其他渠道忽略
    if scan_type is not None and scan_type not in (1, 2):
        raise HTTPException(status_code=400, detail="无效的扫码方式")

    pkg = package_service.get(package_id)
    if not pkg or not pkg.get("is_enabled"):
        raise HTTPException(status_code=400, detail="套餐不存在或已禁用")

    # 构造回调 base_url（优先用 X-Forwarded 头，fallback 到请求 base）
    forwarded_proto = request.headers.get("x-forwarded-proto", "https")
    forwarded_host = request.headers.get("x-forwarded-host", "")
    if forwarded_host:
        base_url = f"{forwarded_proto}://{forwarded_host}"
    else:
        base_url = str(request.base_url).rstrip("/")

    # 同步跳转 returnUrl 需指向前端页面（/payment/result 是 Vue 路由）：
    # 开发环境前后端分离（5173/8000），请求经 Vite 代理转发后 base_url 是后端地址，
    # 故用浏览器 POST 必带的 Origin 头推导前端 origin，缺省回落 base_url
    frontend_base_url = request.headers.get("origin") or base_url

    try:
        result = order_service.create(
            user_id=user["id"],
            channel_key=channel_key,
            package=pkg,
            base_url=base_url,
            scan_type=scan_type,
            frontend_base_url=frontend_base_url,
        )
        return {"success": True, "data": result, "message": ""}
    except PaymentError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/orders/{order_no}/status")
async def get_order_status(order_no: str, request: Request, user: dict = Depends(get_current_user)):
    """轮询订单状态（含主动查单兜底）"""
    forwarded_proto = request.headers.get("x-forwarded-proto", "https")
    forwarded_host = request.headers.get("x-forwarded-host", "")
    base_url = f"{forwarded_proto}://{forwarded_host}" if forwarded_host else str(request.base_url).rstrip("/")

    result = order_service.get_status(order_no, user["id"], base_url)
    if result["status"] == "forbidden":
        raise HTTPException(status_code=403, detail="无权查看此订单")
    if result["status"] == "not_found":
        raise HTTPException(status_code=404, detail="订单不存在")
    return {"success": True, "data": result, "message": ""}


@router.get("/orders")
async def list_my_orders(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    user: dict = Depends(get_current_user),
):
    """我的充值记录（分页）"""
    result = order_service.list_user_orders(user["id"], page, limit)
    return {"success": True, "data": result, "message": ""}


# ── 回调（免登录，验签即鉴权）──


@router.post("/notify/wechat")
async def wechat_notify(request: Request):
    """微信支付异步回调"""
    body = await request.body()
    headers = dict(request.headers)

    provider_cls = payment_registry.get("wechat_native")
    if not provider_cls:
        logger.error("微信支付 Provider 未注册")
        return Response(content='{"code":"FAIL","message":"provider not available"}', status_code=500)

    channel = channel_config_service.get_raw("wechat_native")
    if not channel:
        return Response(content='{"code":"FAIL","message":"channel not configured"}', status_code=500)

    provider = payment_registry.create_provider("wechat_native", channel.get("credentials", {}))
    if not provider:
        return Response(content='{"code":"FAIL","message":"provider error"}', status_code=500)

    try:
        result = provider.verify_notify(headers, body)
        ok = order_service.mark_paid(
            order_no=result.out_trade_no,
            channel_trade_no=result.channel_trade_no,
            amount_fen=result.amount_fen,
            paid_at=result.paid_at,
            notify_raw=result.raw,
        )
        return provider.notify_response(ok)
    except PaymentError as e:
        logger.error(f"微信回调处理失败: {e}", exc_info=True)
        return provider.notify_response(False)


@router.post("/notify/alipay")
async def alipay_notify(request: Request):
    """支付宝异步回调"""
    body = await request.body()
    headers = dict(request.headers)

    provider_cls = payment_registry.get("alipay_page")
    if not provider_cls:
        logger.error("支付宝 Provider 未注册")
        return Response(content="fail", media_type="text/plain")

    channel = channel_config_service.get_raw("alipay_page")
    if not channel:
        return Response(content="fail", media_type="text/plain")

    provider = payment_registry.create_provider("alipay_page", channel.get("credentials", {}))
    if not provider:
        return Response(content="fail", media_type="text/plain")

    try:
        result = provider.verify_notify(headers, body)
        ok = order_service.mark_paid(
            order_no=result.out_trade_no,
            channel_trade_no=result.channel_trade_no,
            amount_fen=result.amount_fen,
            paid_at=result.paid_at,
            notify_raw=result.raw,
        )
        return provider.notify_response(ok)
    except PaymentError as e:
        logger.error(f"支付宝回调处理失败: {e}", exc_info=True)
        return provider.notify_response(False)


@router.get("/notify/scan_pay")
async def scan_pay_notify(request: Request):
    """扫码支付异步回调（平台以 GET 携带 query 参数通知）"""
    query_bytes = (request.url.query or "").encode("utf-8")

    provider_cls = payment_registry.get("scan_pay")
    if not provider_cls:
        logger.error("扫码支付 Provider 未注册")
        return Response(content="error_sign", media_type="text/plain")

    channel = channel_config_service.get_raw("scan_pay")
    if not channel:
        return Response(content="error_sign", media_type="text/plain")

    provider = payment_registry.create_provider("scan_pay", channel.get("credentials", {}))
    if not provider:
        return Response(content="error_sign", media_type="text/plain")

    try:
        result = provider.verify_notify(dict(request.headers), query_bytes)
        ok = order_service.mark_paid(
            order_no=result.out_trade_no,
            channel_trade_no=result.channel_trade_no,
            amount_fen=result.amount_fen,
            paid_at=result.paid_at,
            notify_raw=result.raw,
        )
        return provider.notify_response(ok)
    except PaymentError as e:
        logger.error(f"扫码支付回调处理失败: {e}", exc_info=True)
        return provider.notify_response(False)
