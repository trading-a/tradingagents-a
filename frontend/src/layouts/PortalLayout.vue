<template>
  <div class="portal-layout">
    <!-- Header / Navigation -->
    <header class="portal-header" :class="{ scrolled: isScrolled }">
      <div class="header-inner">
        <!-- Logo -->
        <router-link to="/" class="logo-area">
          <img src="/logo.svg" alt="TradingAgents-A" class="logo-img" />
          <span class="logo-text">TradingAgents-A</span>
        </router-link>

        <!-- Desktop Nav -->
        <nav class="desktop-nav">
          <router-link to="/" class="nav-link" :class="{ active: isActive('/') }">
            <el-icon><HomeFilled /></el-icon>
            <span>首页</span>
          </router-link>
          <router-link to="/how-it-works" class="nav-link" :class="{ active: isActive('/how-it-works') }">
            <el-icon><Share /></el-icon>
            <span>原理</span>
          </router-link>
          <router-link to="/papers" class="nav-link" :class="{ active: isActive('/papers') }">
            <el-icon><Document /></el-icon>
            <span>论文</span>
          </router-link>
          <router-link to="/about" class="nav-link" :class="{ active: isActive('/about') }">
            <el-icon><InfoFilled /></el-icon>
            <span>关于</span>
          </router-link>
        </nav>

        <!-- Right side actions -->
        <div class="header-actions">
          <el-tooltip content="切换主题" placement="bottom">
            <el-button type="text" @click="appStore.toggleTheme()" class="action-btn">
              <el-icon>
                <Sunny v-if="appStore.isDarkTheme" />
                <Moon v-else />
              </el-icon>
            </el-button>
          </el-tooltip>

          <template v-if="authStore.isAuthenticated">
            <router-link to="/dashboard" class="console-btn">
              <el-icon><Monitor /></el-icon>
              <span>控制台</span>
            </router-link>
            <el-dropdown trigger="click">
              <span class="user-avatar">
                <el-avatar :size="32" :src="authStore.userAvatar" />
                <span class="username">{{ authStore.userDisplayName }}</span>
              </span>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item icon="Monitor" @click="$router.push('/dashboard')">控 制 台</el-dropdown-item>
                  <el-dropdown-item icon="Wallet" @click="$router.push('/billing/transactions')">消费记录</el-dropdown-item>
                  <el-dropdown-item icon="SwitchButton" divided @click="handleLogout">退出登录</el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </template>
          <template v-else>
            <router-link to="/login" class="text-link">
              <el-icon><User /></el-icon>
              <span>登录</span>
            </router-link>
            <router-link to="/register" class="primary-link">
              <el-icon><Plus /></el-icon>
              <span>注册</span>
            </router-link>
          </template>

          <!-- Mobile hamburger -->
          <button class="hamburger" @click="mobileMenuOpen = true">
            <el-icon :size="24"><Menu /></el-icon>
          </button>
        </div>
      </div>
    </header>

    <!-- Mobile Drawer -->
    <el-drawer
      v-model="mobileMenuOpen"
      direction="rtl"
      size="280px"
      :with-header="false"
    >
      <nav class="mobile-nav">
        <router-link to="/" class="mobile-link" @click="mobileMenuOpen = false">
          <el-icon><HomeFilled /></el-icon> 首页
        </router-link>
        <router-link to="/how-it-works" class="mobile-link" @click="mobileMenuOpen = false">
          <el-icon><Share /></el-icon> 原理
        </router-link>
        <router-link to="/papers" class="mobile-link" @click="mobileMenuOpen = false">
          <el-icon><Document /></el-icon> 论文
        </router-link>
        <router-link to="/about" class="mobile-link" @click="mobileMenuOpen = false">
          <el-icon><InfoFilled /></el-icon> 关于
        </router-link>
        <div class="mobile-divider" />
        <template v-if="authStore.isAuthenticated">
          <router-link to="/dashboard" class="mobile-link" @click="mobileMenuOpen = false">
            <el-icon><Monitor /></el-icon> 控制台
          </router-link>
          <a class="mobile-link logout-link" @click="handleLogout">退出登录</a>
        </template>
        <template v-else>
          <router-link to="/login" class="mobile-link" @click="mobileMenuOpen = false">
            <el-icon><User /></el-icon> 登录
          </router-link>
          <router-link to="/register" class="mobile-link primary-mobile" @click="mobileMenuOpen = false">
            <el-icon><Plus /></el-icon> 注册
          </router-link>
        </template>
      </nav>
    </el-drawer>

    <!-- Page Content -->
    <main class="portal-content">
      <router-view v-slot="{ Component }">
        <transition name="fade" mode="out-in">
          <component :is="Component" />
        </transition>
      </router-view>
    </main>

    <!-- Footer -->
    <footer class="portal-footer">
      <div class="footer-inner">
        <div class="footer-grid">
          <!-- Brand -->
          <div class="footer-col brand-col">
            <div class="footer-logo">
              <img src="/logo.svg" alt="TradingAgents-A" />
              <span>TradingAgents-A</span>
            </div>
            <p class="brand-desc">AI驱动的多智能体股票分析平台</p>
            <p class="copyright">&copy; 2025 TradingAgents-A v1.0.0</p>
          </div>

          <!-- Quick Links -->
          <div class="footer-col">
            <h4>快速链接</h4>
            <div class="link-grid">
              <router-link to="/">首页</router-link>
              <router-link to="/how-it-works">原理</router-link>
              <router-link to="/papers">论文</router-link>
              <router-link to="/about">关于</router-link>
              <router-link to="/login">登录</router-link>
              <router-link to="/register">注册</router-link>
            </div>
          </div>

          <!-- Resources -->
          <div class="footer-col">
            <h4>相关资源</h4>
            <a href="https://arxiv.org/abs/2412.20138" target="_blank" rel="noopener">📄 学术论文</a>
            <a href="https://github.com/TauricResearch/TradingAgents" target="_blank" rel="noopener">🔗 开源项目</a>
            <a href="/about">📖 关于我们</a>
          </div>
        </div>

        <div class="footer-disclaimer">
          免责声明：本平台分析结果由 AI 自动生成，仅供学习、研究与交流，不构成任何投资建议。市场有风险，投资需谨慎。
        </div>
      </div>
    </footer>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'
import { Menu, Monitor, HomeFilled, Share, Document, InfoFilled, User, Plus, Sunny, Moon } from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'
import { useAppStore } from '@/stores/app'

const route = useRoute()
const authStore = useAuthStore()
const appStore = useAppStore()

const isScrolled = ref(false)
const mobileMenuOpen = ref(false)

function isActive(path: string): boolean {
  if (path === '/') return route.path === '/'
  return route.path.startsWith(path)
}

function handleLogout() {
  mobileMenuOpen.value = false
  authStore.logout()
}

function onScroll() {
  isScrolled.value = window.scrollY > 10
}

onMounted(() => {
  window.addEventListener('scroll', onScroll)
})

onUnmounted(() => {
  window.removeEventListener('scroll', onScroll)
})
</script>

<style lang="scss" scoped>
// === Header ===
.portal-header {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  z-index: 1000;
  height: 64px;
  background: rgba(255, 255, 255, 0.85);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid transparent;
  transition: all 0.3s ease;

  &.scrolled {
    border-bottom-color: var(--el-border-color-lighter);
    box-shadow: 0 1px 6px rgba(0, 0, 0, 0.06);
  }
}

.header-inner {
  max-width: 1200px;
  margin: 0 auto;
  height: 100%;
  display: flex;
  align-items: center;
  padding: 0 24px;
  gap: 40px;
}

.logo-area {
  display: flex;
  align-items: center;
  gap: 8px;
  text-decoration: none;
  flex-shrink: 0;

  .logo-img {
    width: 32px;
    height: 32px;
  }

  .logo-text {
    font-size: 18px;
    font-weight: 700;
    color: var(--el-text-color-primary);
  }
}

.desktop-nav {
  display: flex;
  gap: 4px;
  flex: 1;
}

.nav-link {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  font-size: 15px;
  color: var(--el-text-color-regular);
  text-decoration: none;
  transition: all 0.2s;

  &:hover {
    color: var(--el-color-primary);
    background: var(--el-color-primary-light-9);
  }

  &.active {
    color: var(--el-color-primary);
    font-weight: 600;
    background: var(--el-color-primary-light-8);
  }
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-shrink: 0;
}

.text-link {
  display: flex;
  align-items: center;
  gap: 4px;
  color: var(--el-text-color-regular);
  text-decoration: none;
  font-size: 14px;
  padding: 6px 12px;

  &:hover { color: var(--el-color-primary); }
}

.primary-link {
  display: flex;
  align-items: center;
  gap: 4px;
  background: var(--el-color-primary);
  color: #fff;
  text-decoration: none;
  font-size: 14px;
  padding: 6px 20px;
  font-weight: 500;

  &:hover { opacity: 0.9; }
}

.console-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 16px;
  color: var(--el-color-primary);
  text-decoration: none;
  font-size: 14px;
  font-weight: 500;
  border: 1px solid var(--el-color-primary);

  &:hover {
    background: var(--el-color-primary-light-9);
  }
}

.user-avatar {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  padding: 4px 8px;

  &:hover { background: var(--el-fill-color-light); }

  .username { font-size: 13px; color: var(--el-text-color-regular); }
}

.action-btn {
  background: none;
  border: none;
  color: var(--el-text-color-regular);
  font-size: 18px;
  padding: 4px;
  cursor: pointer;

  &:hover {
    color: var(--el-color-primary);
    background: var(--el-fill-color-light);
  }
}

.hamburger {
  display: none;
  background: none;
  border: none;
  color: var(--el-text-color-primary);
  cursor: pointer;
  padding: 4px;
}

// === Mobile ===
.mobile-nav {
  display: flex;
  flex-direction: column;
  padding: 20px;
  gap: 4px;
}

.mobile-link {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 16px;
  font-size: 16px;
  color: var(--el-text-color-primary);
  text-decoration: none;

  &:hover { background: var(--el-fill-color-light); }
  &.primary-mobile {
    background: var(--el-color-primary);
    color: #fff;
    text-align: center;
    margin-top: 8px;
  }
  &.logout-link {
    color: var(--el-color-danger);
  }
}

.mobile-divider {
  height: 1px;
  background: var(--el-border-color-light);
  margin: 8px 0;
}

// === Content ===
.portal-content {
  min-height: calc(100vh - 64px - 300px); // header + footer offset
  margin-top: 64px; // offset for fixed header
}

.fade-enter-active,
.fade-leave-active { transition: opacity 0.2s ease; }
.fade-enter-from,
.fade-leave-to { opacity: 0; }

// === Footer ===
.portal-footer {
  background: #1a1a2e;
  color: rgba(255, 255, 255, 0.7);
  padding: 48px 24px 24px;
}

.footer-inner {
  max-width: 1200px;
  margin: 0 auto;
}

.footer-grid {
  display: grid;
  grid-template-columns: 2fr 1fr 1fr;
  gap: 40px;
  padding-bottom: 32px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
}

.footer-col {
  display: flex;
  flex-direction: column;
  gap: 8px;

  h4 {
    color: #fff;
    font-size: 15px;
    font-weight: 600;
    margin: 0 0 8px 0;
  }

  a {
    color: rgba(255, 255, 255, 0.6);
    text-decoration: none;
    font-size: 14px;
    line-height: 2;

    &:hover { color: #fff; }
  }

  .link-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0 16px;

    a { line-height: 2; }
  }
}

.footer-logo {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;

  img { width: 28px; height: 28px; }
  span { font-size: 18px; font-weight: 700; color: #fff; }
}

.brand-desc {
  font-size: 14px;
  margin: 0 0 4px 0;
}

.copyright {
  font-size: 12px;
  opacity: 0.5;
  margin: 8px 0 0 0;
}

.footer-disclaimer {
  margin-top: 20px;
  font-size: 12px;
  opacity: 0.45;
  line-height: 1.6;
  text-align: center;
}

// === Responsive ===
@media (max-width: 768px) {
  .desktop-nav,
  .header-actions .text-link,
  .header-actions .primary-link,
  .header-actions .console-btn,
  .header-actions .user-avatar .username {
    display: none;
  }

  .hamburger { display: block; }

  .header-inner { gap: 12px; }

  .footer-grid {
    grid-template-columns: 1fr;
    gap: 24px;
  }
}
</style>
