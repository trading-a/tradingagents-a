<template>
  <div class="landing-page">
    <!-- Hero Section -->
    <section class="hero">
      <div class="hero-inner">
        <div class="hero-left">
          <div class="hero-illustration">
            <div class="illus-card card-market">📊</div>
            <div class="illus-card card-fund">📈</div>
            <div class="illus-card card-news">📰</div>
            <div class="illus-card card-risk">🛡️</div>
            <div class="illus-center">
              <img src="/logo.svg" alt="AI" class="illus-logo" />
              <span>Multi-Agent AI</span>
            </div>
          </div>
        </div>

        <div class="hero-right">
          <h1 class="hero-title">AI多智能体股票分析平台</h1>
          <p class="hero-subtitle">7×24 小时，多维度智能分析，为你揭开市场迷雾</p>

          <div class="hero-stats">
            <div class="stat-item">
              <span class="stat-num">10+</span>
              <span class="stat-label">LLM 模型</span>
            </div>
            <div class="stat-divider" />
            <div class="stat-item">
              <span class="stat-num">3</span>
              <span class="stat-label">大市场覆盖</span>
            </div>
            <div class="stat-divider" />
            <div class="stat-item">
              <span class="stat-num">500</span>
              <span class="stat-label">新用户体验点</span>
            </div>
          </div>

          <div class="hero-actions">
            <router-link to="/register" class="cta-primary">
              免费注册，领取 500 点算力
              <el-icon><ArrowRight /></el-icon>
            </router-link>
            <router-link to="/how-it-works" class="cta-secondary">
              了解工作原理 →
            </router-link>
          </div>
        </div>
      </div>
    </section>

    <!-- Value Cards -->
    <section class="value-section">
      <div class="section-inner">
        <h2 class="section-title">为什么选择 TradingAgents-A？</h2>
        <p class="section-desc">基于前沿多智能体技术，让 AI 成为你的私人投研团队</p>

        <div class="value-grid">
          <div class="value-card">
            <div class="card-icon">🤖</div>
            <h3>多智能体协作决策</h3>
            <p>
              市场分析师 + 基本面分析师 + 新闻分析师 + 社媒分析师，多角色 LLM Agent
              并行协作，模拟真实投研团队的决策过程。
            </p>
          </div>

          <div class="value-card">
            <div class="card-icon">🔍</div>
            <h3>多维度深度洞察</h3>
            <p>
              技术面分析、基本面评估、情绪分析、多空辩论，从多个角度审视每一笔投资机会，
              不遗漏任何关键信号。
            </p>
          </div>

          <div class="value-card">
            <div class="card-icon">💎</div>
            <h3>成本透明 按量计费</h3>
            <p>
              1 元 = 100 点算力，按实际 LLM Token 消耗扣费。用多少付多少，新用户注册即送
              500 点（价值 ¥5）。
            </p>
          </div>
        </div>
      </div>
    </section>

    <!-- Bottom CTA -->
    <section class="cta-section">
      <div class="section-inner">
        <h2>准备好开始你的 AI 投资分析了吗？</h2>
        <p>注册即送 500 点体验金，即刻体验多智能体股票分析。</p>
        <router-link to="/register" class="cta-primary cta-large">
          免费注册
          <el-icon><ArrowRight /></el-icon>
        </router-link>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { ArrowRight } from '@element-plus/icons-vue'
</script>

<style lang="scss" scoped>
// === Hero ===
.hero {
  background: linear-gradient(135deg, #f0f4ff 0%, #e8edff 40%, #f5f3ff 100%);
  padding: 80px 24px 80px;
}

.hero-inner {
  max-width: 1200px;
  margin: 0 auto;
  display: flex;
  align-items: center;
  gap: 60px;
}

.hero-left {
  flex: 1;
  display: flex;
  justify-content: center;
}

.hero-illustration {
  position: relative;
  width: 320px;
  height: 320px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.illus-card {
  position: absolute;
  width: 72px;
  height: 72px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 32px;
  background: #fff;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.08);
  animation: float 3s ease-in-out infinite;

  &.card-market { top: 0; left: 50%; transform: translateX(-50%); }
  &.card-fund { right: 0; top: 50%; transform: translateY(-50%); animation-delay: 0.5s; }
  &.card-news { bottom: 0; left: 50%; transform: translateX(-50%); animation-delay: 1s; }
  &.card-risk { left: 0; top: 50%; transform: translateY(-50%); animation-delay: 1.5s; }
}

@keyframes float {
  0%, 100% { transform: translateY(0) translateX(0); }
  50% { transform: translateY(-8px) translateX(0); }
}

.illus-center {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;

  .illus-logo {
    width: 64px;
    height: 64px;
    animation: pulse 2s ease-in-out infinite;
  }

  span {
    font-size: 13px;
    font-weight: 600;
    color: var(--el-color-primary);
  }
}

@keyframes pulse {
  0%, 100% { transform: scale(1); }
  50% { transform: scale(1.08); }
}

.hero-right {
  flex: 1;
}

.hero-title {
  font-size: 42px;
  font-weight: 800;
  line-height: 1.25;
  margin: 0 0 20px 0;
  background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.hero-subtitle {
  font-size: 18px;
  color: var(--el-text-color-secondary);
  line-height: 1.6;
  margin: 0 0 32px 0;
}

.hero-stats {
  display: flex;
  align-items: center;
  gap: 24px;
  margin-bottom: 36px;
}

.stat-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.stat-num {
  font-size: 28px;
  font-weight: 700;
  color: var(--el-color-primary);
}

.stat-label {
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

.stat-divider {
  width: 1px;
  height: 36px;
  background: var(--el-border-color);
}

.hero-actions {
  display: flex;
  align-items: center;
  gap: 20px;
}

.cta-primary {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  background: var(--el-color-primary);
  color: #fff;
  padding: 14px 32px;
  font-size: 16px;
  font-weight: 600;
  text-decoration: none;
  transition: all 0.2s;

  &:hover { opacity: 0.9; transform: translateY(-1px); box-shadow: 0 4px 12px rgba(64, 158, 255, 0.4); }
}

.cta-large {
  padding: 16px 40px;
  font-size: 18px;
}

.cta-secondary {
  color: var(--el-text-color-regular);
  text-decoration: none;
  font-size: 15px;

  &:hover { color: var(--el-color-primary); }
}

// === Value Cards ===
.value-section {
  padding: 80px 24px;
  background: #fff;
}

.section-inner {
  max-width: 1200px;
  margin: 0 auto;
}

.section-title {
  font-size: 32px;
  font-weight: 700;
  text-align: center;
  margin: 0 0 12px 0;
  color: #1a1a2e;
}

.section-desc {
  text-align: center;
  color: var(--el-text-color-secondary);
  margin: 0 0 48px 0;
  font-size: 16px;
}

.value-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 32px;
}

.value-card {
  padding: 36px 28px;
  border: 1px solid var(--el-border-color-lighter);
  transition: all 0.3s;

  &:hover {
    border-color: var(--el-color-primary-light-5);
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.06);
    transform: translateY(-2px);
  }

  .card-icon {
    font-size: 40px;
    margin-bottom: 16px;
  }

  h3 {
    font-size: 18px;
    font-weight: 600;
    margin: 0 0 12px 0;
    color: #1a1a2e;
  }

  p {
    font-size: 14px;
    line-height: 1.7;
    color: var(--el-text-color-secondary);
    margin: 0;
  }
}

// === Bottom CTA ===
.cta-section {
  padding: 64px 24px;
  background: linear-gradient(135deg, #f0f4ff, #f5f3ff);
  text-align: center;

  h2 {
    font-size: 28px;
    font-weight: 700;
    margin: 0 0 12px 0;
  }

  p {
    color: var(--el-text-color-secondary);
    margin: 0 0 28px 0;
    font-size: 16px;
  }
}

// === Responsive ===
@media (max-width: 768px) {
  .hero-inner {
    flex-direction: column;
    gap: 40px;
  }

  .hero-illustration { width: 240px; height: 240px; }
  .illus-card { width: 56px; height: 56px; font-size: 24px; }

  .hero-title { font-size: 30px; }
  .hero-stats { gap: 12px; }
  .stat-num { font-size: 22px; }
  .hero-actions { flex-direction: column; align-items: flex-start; }

  .value-grid { grid-template-columns: 1fr; }
  .section-title { font-size: 24px; }
}
</style>
