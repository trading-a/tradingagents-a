<template>
  <div class="admin-layout">
    <!-- 侧边栏 -->
    <aside class="admin-sidebar">
      <div class="sidebar-header">
        <router-link to="/" class="logo-link">
          <img src="/logo.svg" alt="Logo" class="logo-img" />
          <span class="logo-text">管理后台</span>
        </router-link>
      </div>

      <nav class="sidebar-nav">
        <el-menu
          :default-active="activeMenu"
          :router="true"
          :unique-opened="true"
          background-color="transparent"
          text-color="var(--el-text-color-primary)"
        >
          <el-menu-item index="/admin/dashboard">
            <el-icon><Odometer /></el-icon>
            <span>运营概览</span>
          </el-menu-item>
          <el-menu-item index="/admin/users">
            <el-icon><User /></el-icon>
            <span>用户管理</span>
          </el-menu-item>
          <el-menu-item index="/admin/activities">
            <el-icon><DataAnalysis /></el-icon>
            <span>用户行为分析</span>
          </el-menu-item>
          <el-menu-item index="/admin/pricing">
            <el-icon><Coin /></el-icon>
            <span>定价配置</span>
          </el-menu-item>
          <el-menu-item index="/admin/transactions">
            <el-icon><List /></el-icon>
            <span>交易流水</span>
          </el-menu-item>
          <el-sub-menu index="/admin/payment">
            <template #title>
              <el-icon><Wallet /></el-icon>
              <span>支付管理</span>
            </template>
            <el-menu-item index="/admin/payment/channels">支付渠道配置</el-menu-item>
            <el-menu-item index="/admin/payment/packages">充值套餐管理</el-menu-item>
            <el-menu-item index="/admin/payment/orders">支付订单</el-menu-item>
          </el-sub-menu>
          <el-menu-item index="/admin/reports">
            <el-icon><Document /></el-icon>
            <span>报告管理</span>
          </el-menu-item>
        </el-menu>
      </nav>

      <div class="sidebar-footer">
        <router-link to="/" class="back-link">
          <el-icon><ArrowLeft /></el-icon>
          <span>返回主页</span>
        </router-link>
      </div>
    </aside>

    <!-- 主内容区 -->
    <div class="main-container">
      <header class="admin-header">
        <div class="header-left">
          <h2 class="page-title">{{ pageTitle }}</h2>
        </div>
        <div class="header-right">
          <span class="admin-label">管理员</span>
        </div>
      </header>

      <main class="main-content">
        <router-view v-slot="{ Component }">
          <transition name="fade" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </main>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { Odometer, User, Coin, List, Document, DataAnalysis, ArrowLeft, Wallet } from '@element-plus/icons-vue'

const route = useRoute()

const activeMenu = computed(() => {
  const path = route.path
  if (path.startsWith('/admin/users')) return '/admin/users'
  if (path.startsWith('/admin/activities')) return '/admin/activities'
  if (path.startsWith('/admin/pricing')) return '/admin/pricing'
  if (path.startsWith('/admin/transactions')) return '/admin/transactions'
  if (path.startsWith('/admin/payment/channels')) return '/admin/payment/channels'
  if (path.startsWith('/admin/payment/packages')) return '/admin/payment/packages'
  if (path.startsWith('/admin/payment/orders')) return '/admin/payment/orders'
  if (path.startsWith('/admin/reports')) return '/admin/reports'
  return '/admin/dashboard'
})

const pageTitle = computed(() => {
  const titleMap: Record<string, string> = {
    AdminDashboard: '运营概览',
    AdminUsers: '用户管理',
    AdminUserDetail: '用户详情',
    AdminActivities: '用户行为分析',
    AdminPricing: '定价配置',
    AdminTransactions: '交易流水',
    AdminPaymentChannels: '支付渠道配置',
    AdminRechargePackages: '充值套餐管理',
    AdminPaymentOrders: '支付订单管理',
    AdminReports: '报告管理',
  }
  return titleMap[(route.name as string)] || '管理后台'
})
</script>

<style scoped lang="scss">
.admin-layout {
  min-height: 100vh;
  display: flex;
  background-color: var(--el-bg-color-page);
}

.admin-sidebar {
  position: fixed;
  top: 0;
  left: 0;
  width: 220px;
  height: 100vh;
  background-color: var(--el-bg-color);
  border-right: 1px solid var(--el-border-color-light);
  display: flex;
  flex-direction: column;
  z-index: 1000;

  .sidebar-header {
    height: 60px;
    display: flex;
    align-items: center;
    padding: 0 20px;
    border-bottom: 1px solid var(--el-border-color-lighter);

    .logo-link {
      display: flex;
      align-items: center;
      gap: 10px;
      text-decoration: none;
      color: var(--el-text-color-primary);

      .logo-img {
        width: 28px;
        height: 28px;
      }

      .logo-text {
        font-size: 16px;
        font-weight: 600;
        white-space: nowrap;
      }
    }
  }

  .sidebar-nav {
    flex: 1;
    overflow-y: auto;
    padding: 8px 0;

    :deep(.el-menu) {
      border-right: none;

      .el-menu-item {
        margin: 2px 8px;

        &:hover {
          background-color: var(--el-color-primary-light-9);
        }

        &.is-active {
          background-color: var(--el-color-primary-light-8);
          color: var(--el-color-primary);
        }
      }
    }
  }

  .sidebar-footer {
    padding: 12px 20px;
    border-top: 1px solid var(--el-border-color-lighter);

    .back-link {
      display: flex;
      align-items: center;
      gap: 6px;
      font-size: 13px;
      color: var(--el-text-color-secondary);
      text-decoration: none;
      transition: color 0.2s;

      &:hover {
        color: var(--el-color-primary);
      }
    }
  }
}

.main-container {
  margin-left: 220px;
  flex: 1;
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.admin-header {
  height: 60px;
  background-color: var(--el-bg-color);
  border-bottom: 1px solid var(--el-border-color-light);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  position: sticky;
  top: 0;
  z-index: 999;

  .page-title {
    font-size: 18px;
    font-weight: 600;
    margin: 0;
    color: var(--el-text-color-primary);
  }

  .admin-label {
    display: inline-flex;
    align-items: center;
    padding: 2px 10px;
    font-size: 12px;
    background-color: var(--el-color-danger-light-9);
    color: var(--el-color-danger);
    font-weight: 500;
  }
}

.main-content {
  flex: 1;
  padding: 24px;
}

// Page transition
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

@media (max-width: 768px) {
  .admin-sidebar {
    width: 64px;

    .logo-text,
    :deep(.el-menu-item span),
    .sidebar-footer .back-link span {
      display: none;
    }
  }

  .main-container {
    margin-left: 64px;
  }
}
</style>
