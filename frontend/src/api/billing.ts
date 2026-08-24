/**
 * Billing API — 余额查询、消费流水、定价查询
 */

import { ApiClient } from './request'
import type { ApiResponse } from './request'

export interface BalanceResponse {
  balance_points: number
}

export interface TransactionItem {
  _id: string
  user_id: string
  type: 'topup' | 'deduct' | 'gift' | 'refund' | 'recharge'
  amount_points: number
  balance_after: number
  reason: string
  analysis_id?: string
  created_at: string
}

export interface TransactionListResponse {
  items: TransactionItem[]
  total: number
  page: number
  limit: number
}

export interface PricingItem {
  provider: string
  model_name: string
  points_input_per_1k: number
  points_output_per_1k: number
}

/**
 * 获取当前用户余额
 */
export function getBalance(): Promise<ApiResponse<BalanceResponse>> {
  return ApiClient.get<BalanceResponse>('/api/billing/balance')
}

/**
 * 获取消费流水（分页）
 */
export function getTransactions(
  page: number = 1,
  limit: number = 20
): Promise<ApiResponse<TransactionListResponse>> {
  return ApiClient.get<TransactionListResponse>('/api/billing/transactions', { page, limit })
}

/**
 * 获取各模型当前定价
 */
export function getPricing(): Promise<ApiResponse<PricingItem[]>> {
  return ApiClient.get<PricingItem[]>('/api/billing/pricing')
}
