import type { RouteRecordRaw } from 'vue-router'

export const adminRoutes: RouteRecordRaw[] = [
  {
    path: '/admin',
    component: () => import('@/layouts/AdminLayout.vue'),
    meta: { requiresAuth: true, requiresAdmin: true },
    redirect: '/admin/dashboard',
    children: [
      {
        path: 'dashboard',
        name: 'AdminDashboard',
        component: () => import('@/views/Admin/Dashboard.vue'),
        meta: { title: '运营概览' },
      },
      {
        path: 'users',
        name: 'AdminUsers',
        component: () => import('@/views/Admin/Users.vue'),
        meta: { title: '用户管理' },
      },
      {
        path: 'users/:id',
        name: 'AdminUserDetail',
        component: () => import('@/views/Admin/UserDetail.vue'),
        meta: { title: '用户详情' },
      },
      {
        path: 'activities',
        name: 'AdminActivities',
        component: () => import('@/views/Admin/ActivityAnalysis.vue'),
        meta: { title: '用户行为分析' },
      },
      {
        path: 'pricing',
        name: 'AdminPricing',
        component: () => import('@/views/Admin/Pricing.vue'),
        meta: { title: '定价配置' },
      },
      {
        path: 'transactions',
        name: 'AdminTransactions',
        component: () => import('@/views/Admin/Transactions.vue'),
        meta: { title: '交易流水' },
      },
      {
        path: 'reports',
        name: 'AdminReports',
        component: () => import('@/views/Admin/Reports.vue'),
        meta: { title: '报告管理' },
      },
      {
        path: 'payment/channels',
        name: 'AdminPaymentChannels',
        component: () => import('@/views/Admin/PaymentChannels.vue'),
        meta: { title: '支付渠道配置' },
      },
      {
        path: 'payment/packages',
        name: 'AdminRechargePackages',
        component: () => import('@/views/Admin/RechargePackages.vue'),
        meta: { title: '充值套餐管理' },
      },
      {
        path: 'payment/orders',
        name: 'AdminPaymentOrders',
        component: () => import('@/views/Admin/PaymentOrders.vue'),
        meta: { title: '支付订单管理' },
      },
    ],
  },
]
