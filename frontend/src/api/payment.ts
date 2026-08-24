/**
 * Payment API — 支付渠道、套餐、订单
 */

import { ApiClient } from './request'
import type { ApiResponse } from './request'

// ── 渠道 ──

export interface PaymentChannelItem {
  _id: string
  channel_key: string
  display_name: string
  icon: string
  priority: number
  extra_config?: Record<string, any>
}

// ── 套餐 ──

export interface RechargePackageItem {
  _id: string
  name: string
  amount_fen: number
  points: number
  bonus_points: number
  is_enabled: boolean
  sort_order: number
  tag: string
}

// ── 订单 ──

export interface CreateOrderResult {
  order_no: string
  pay_mode: 'qrcode' | 'form_post'
  qr_content: string
  action_url?: string
  fields?: Record<string, string | number>
  expired_at: string
}

export interface OrderStatusResult {
  status: 'pending' | 'paid' | 'expired' | 'closed' | 'refunded' | 'not_found' | 'forbidden'
  message: string
  points: number
}

export interface PaymentOrderItem {
  _id: string
  order_no: string
  user_id: string
  username?: string
  channel_key: string
  package_snapshot: Record<string, any>
  amount_fen: number
  points: number
  bonus_points: number
  status: string
  channel_trade_no: string
  paid_at: string | null
  credited: boolean
  created_at: string
  expired_at: string
}

export interface OrderListResponse {
  items: PaymentOrderItem[]
  total: number
  page: number
  limit: number
}

// ── Admin 类型 ──

export interface AdminPaymentChannel {
  _id: string
  channel_key: string
  display_name: string
  icon: string
  is_enabled: boolean
  priority: number
  credentials: Record<string, any>
  extra_config: Record<string, any>
}

export interface AdminRechargePackage {
  _id?: string
  name: string
  amount_fen: number
  points: number
  bonus_points: number
  is_enabled: boolean
  sort_order: number
  tag: string
}

// ── 用户端 API ──

/** 启用渠道列表 */
export function getChannels(): Promise<ApiResponse<PaymentChannelItem[]>> {
  return ApiClient.get('/api/payment/channels')
}

/** 启用套餐列表 */
export function getPackages(): Promise<ApiResponse<RechargePackageItem[]>> {
  return ApiClient.get('/api/payment/packages')
}

/** 创建支付订单 */
export function createOrder(data: {
  package_id: string
  channel_key: string
  scan_type?: number // 扫码支付：1=微信 2=支付宝
}): Promise<ApiResponse<CreateOrderResult>> {
  return ApiClient.post('/api/payment/orders', data)
}

/** 轮询订单状态 */
export function getOrderStatus(orderNo: string): Promise<ApiResponse<OrderStatusResult>> {
  return ApiClient.get(`/api/payment/orders/${orderNo}/status`)
}

/** 我的充值记录 */
export function getMyOrders(page = 1, limit = 20): Promise<ApiResponse<OrderListResponse>> {
  return ApiClient.get('/api/payment/orders', { page, limit })
}

// ── 管理端 API ──

/** 全部渠道（含掩码凭据） */
export function adminGetChannels(): Promise<ApiResponse<AdminPaymentChannel[]>> {
  return ApiClient.get('/api/admin/payment/channels')
}

/** 更新渠道配置 */
export function adminUpdateChannel(
  channelKey: string,
  data: Partial<AdminPaymentChannel>
): Promise<ApiResponse<any>> {
  return ApiClient.put(`/api/admin/payment/channels/${channelKey}`, data)
}

/** 连通性测试 */
export function adminTestChannel(channelKey: string): Promise<ApiResponse<any>> {
  return ApiClient.post(`/api/admin/payment/channels/${channelKey}/test`)
}

/** 全部套餐 */
export function adminGetPackages(): Promise<ApiResponse<AdminRechargePackage[]>> {
  return ApiClient.get('/api/admin/payment/packages')
}

/** 新增套餐 */
export function adminCreatePackage(data: AdminRechargePackage): Promise<ApiResponse<any>> {
  return ApiClient.post('/api/admin/payment/packages', data)
}

/** 更新套餐 */
export function adminUpdatePackage(id: string, data: AdminRechargePackage): Promise<ApiResponse<any>> {
  return ApiClient.put(`/api/admin/payment/packages/${id}`, data)
}

/** 删除套餐 */
export function adminDeletePackage(id: string): Promise<ApiResponse<any>> {
  return ApiClient.delete(`/api/admin/payment/packages/${id}`)
}

/** 全部订单 */
export function adminGetOrders(params: {
  page?: number
  limit?: number
  user_id?: string
  status?: string
  channel_key?: string
}): Promise<ApiResponse<OrderListResponse>> {
  return ApiClient.get('/api/admin/payment/orders', params)
}
