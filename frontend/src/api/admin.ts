/**
 * Admin API - 管理后台接口
 */

import { ApiClient } from './request'
import type { ApiResponse } from './request'

// --- Dashboard ---

export interface AdminDashboard {
  stats: {
    total_users: number
    new_users_today: number
    active_users_7d: number
    active_users_30d: number
    retention_rate_d7: number
    total_topup_points: number
    total_consumed_points: number
    transaction_count: number
  }
  user_growth: Array<{ date: string; new_users: number; active_users: number }>
  daily_active: Array<{ date: string; active_users: number }>
  retention_table: Array<{ cohort: string; users: number; d1: number; d7: number; d30: number }>
  activity_distribution: Array<{ key: string; count: number }>
  user_segments: { high_active: number; medium_active: number; low_active: number; dormant: number }
  function_ranking: Array<{ key: string; count: number }>
  stock_ranking: Array<{ key: string; stock_name?: string; count: number }>
}

// --- Users ---

export interface AdminUserItem {
  _id: string
  username: string
  email: string
  is_active: boolean
  is_admin: boolean
  balance_points: number
  total_topup_points: number
  total_consumed_points: number
  total_analyses: number
  created_at: string
  last_login?: string
  last_analysis_time?: string
  last_login_time?: string
  last_login_ip?: string
  last_login_ip_region?: string
}

export interface AdminUserListResponse {
  users: AdminUserItem[]
  total: number
}

export interface AdminUserBalanceResponse {
  _id: string
  username: string
  email: string
  balance_points: number
  total_topup_points: number
  total_consumed_points: number
  recent_transactions: AdminTransactionItem[]
}

// --- Transactions ---

export interface AdminTransactionItem {
  _id: string
  user_id: string
  username?: string
  type: 'topup' | 'deduct' | 'gift' | 'refund' | 'recharge'
  amount_points: number
  balance_after: number
  reason: string
  analysis_id?: string
  operator?: string
  created_at: string
}

export interface AdminTransactionListResponse {
  items: AdminTransactionItem[]
  total: number
  page: number
  limit: number
}

// --- Pricing ---

export interface AdminPricingItem {
  _id?: string
  provider: string
  model_name: string
  // 成本端（平台支付给 LLM 厂商）：RMB/1k tokens
  cost_input_per_1k: number
  cost_output_per_1k: number
  // 售价端（用户支付）：points/1k tokens，由后端根据 cost × markup 自动计算
  points_input_per_1k: number
  points_output_per_1k: number
  // 溢价系数（成本加成比例），例如 1.3 表示 30% 加成
  markup_ratio: number
  currency?: string
  enabled?: boolean
  created_at?: string
  updated_at?: string
}

// --- API Methods ---

export const adminApi = {
  // Dashboard
  getDashboard: (): Promise<ApiResponse<AdminDashboard>> =>
    ApiClient.get<AdminDashboard>('/api/admin/dashboard'),

  // Users
  getUsers: (skip = 0, limit = 50): Promise<ApiResponse<AdminUserListResponse>> =>
    ApiClient.get<AdminUserListResponse>('/api/admin/users', { skip, limit }),

  getUserBalance: (userId: string): Promise<ApiResponse<AdminUserBalanceResponse>> =>
    ApiClient.get<AdminUserBalanceResponse>(`/api/admin/users/${userId}/balance`),

  topup: (userId: string, points: number, reason: string): Promise<ApiResponse<{ balance_after: number }>> =>
    ApiClient.post(`/api/admin/users/${userId}/topup`, { points, reason }),

  gift: (userId: string, points: number, reason: string): Promise<ApiResponse<{ balance_after: number }>> =>
    ApiClient.post(`/api/admin/users/${userId}/gift`, { points, reason }),

  // Pricing
  getPricing: (): Promise<ApiResponse<AdminPricingItem[]>> =>
    ApiClient.get<AdminPricingItem[]>('/api/admin/pricing'),

  savePricing: (data: Partial<AdminPricingItem>): Promise<ApiResponse<AdminPricingItem>> =>
    ApiClient.post<AdminPricingItem>('/api/admin/pricing', data),

  updatePricing: (id: string, data: Partial<AdminPricingItem>): Promise<ApiResponse<AdminPricingItem>> =>
    ApiClient.put<AdminPricingItem>(`/api/admin/pricing/${id}`, data),

  deletePricing: (id: string): Promise<ApiResponse<any>> =>
    ApiClient.delete(`/api/admin/pricing/${id}`),

  // Transactions
  getTransactions: (params: {
    page?: number
    limit?: number
    user_id?: string
    tx_type?: string
  }): Promise<ApiResponse<AdminTransactionListResponse>> =>
    ApiClient.get<AdminTransactionListResponse>('/api/admin/transactions', params),

  // --- Reports (Admin) ---
  getReports: (params: {
    page?: number
    page_size?: number
    search_keyword?: string
    user_id?: string
    start_date?: string
    end_date?: string
  }): Promise<ApiResponse<AdminReportListResponse>> =>
    ApiClient.get<AdminReportListResponse>('/api/admin/reports/list', params),

  getReportDetail: (reportId: string): Promise<ApiResponse<AdminReportDetail>> =>
    ApiClient.get<AdminReportDetail>(`/api/admin/reports/${reportId}`),

  deleteReport: (reportId: string): Promise<ApiResponse<any>> =>
    ApiClient.delete(`/api/admin/reports/${reportId}`),
}

// --- Admin Report Types ---

export interface AdminReportItem {
  id: string
  analysis_id: string
  user_id: string
  username: string
  stock_symbol: string
  stock_name: string
  market_type: string
  model_info: string
  status: string
  research_depth: number
  created_at: string
  summary: string
}

export interface AdminReportListResponse {
  reports: AdminReportItem[]
  total: number
  page: number
  page_size: number
}

export interface AdminReportDetail {
  id: string
  analysis_id: string
  user_id: string
  stock_symbol: string
  stock_name: string
  market_type: string
  model_info: string
  analysis_date: string
  status: string
  created_at: string
  updated_at: string
  analysts: string[]
  research_depth: number
  summary: string
  reports: Record<string, string>
  recommendation: string
  confidence_score: number
  risk_level: string
  key_points: string[]
  execution_time: number
  tokens_used: number
}
