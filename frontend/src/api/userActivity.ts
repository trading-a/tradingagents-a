/**
 * User Activity API - 用户活动日志接口
 */
import { ApiClient } from './request'
import type { ApiResponse } from './request'

// --- Types ---

export interface UserActivityItem {
  id: string
  activity_type: string
  activity_type_name: string
  action: string
  ip_address: string
  ip_region_str: string
  created_at: string
}

export interface UserActivityListResponse {
  items: UserActivityItem[]
  total: number
  page: number
  page_size: number
}

export interface ActivityStatsData {
  by: string
  data: Array<{ key: string; count: number; username?: string }>
}

export interface UserGrowthItem {
  date: string
  new_users: number
  active_users: number
}

export interface RetentionItem {
  cohort: string
  users: number
  d1: number
  d7: number
  d30: number
}

export interface RankingItem {
  key: string
  count: number
  stock_name?: string
}

export interface AdminActivityItem {
  id: string
  user_id: string
  username: string
  activity_type: string
  activity_type_name: string
  action: string
  details: Record<string, any>
  ip_address: string
  ip_region: { country: string; province: string; city: string; isp: string }
  user_agent: string
  session_id: string
  created_at: string
}

// --- API Methods ---

export const userActivityApi = {
  // 用户端
  getMyActivities: (params: {
    page?: number
    page_size?: number
    date_from?: string
    date_to?: string
    activity_type?: string
  }): Promise<ApiResponse<UserActivityListResponse>> =>
    ApiClient.get<UserActivityListResponse>('/api/user/activities', params),

  getMyStats: (): Promise<ApiResponse<{ total_activities: number; this_month_activities: number; last_activity_time: string | null }>> =>
    ApiClient.get('/api/user/activities/stats'),

  // 管理端
  getAllActivities: (params: {
    page?: number
    page_size?: number
    user_id?: string
    username?: string
    activity_type?: string
    date_from?: string
    date_to?: string
    ip_region?: string
    keyword?: string
  }): Promise<ApiResponse<{ items: AdminActivityItem[]; total: number; page: number; page_size: number }>> =>
    ApiClient.get('/api/admin/activities/list', params),

  getStats: (params: {
    date_from?: string
    date_to?: string
    group_by?: string
  }): Promise<ApiResponse<ActivityStatsData>> =>
    ApiClient.get('/api/admin/activities/stats', params),

  getUserGrowth: (days: number): Promise<ApiResponse<UserGrowthItem[]>> =>
    ApiClient.get('/api/admin/activities/user-growth', { days }),

  getRetention: (date_from: string, date_to: string): Promise<ApiResponse<RetentionItem[]>> =>
    ApiClient.get('/api/admin/activities/retention', { date_from, date_to }),

  getRanking: (params: {
    top_n?: number
    date_from?: string
    date_to?: string
    ranking_type?: string
  }): Promise<ApiResponse<RankingItem[]>> =>
    ApiClient.get('/api/admin/activities/ranking', params),

  exportCsv: (params: {
    date_from?: string
    date_to?: string
    activity_type?: string
  }): Promise<void> =>
    ApiClient.download('/api/admin/activities/export', 'activities.csv', { params }),

  clearActivities: (range: 'all' | 'year' | 'month' | 'week'): Promise<ApiResponse<{ deleted: number; range: string; label: string }>> =>
    ApiClient.delete('/api/admin/activities/clear', { params: { range } }),
}
