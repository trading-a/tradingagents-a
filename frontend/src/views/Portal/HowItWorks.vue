<template>
  <div class="how-it-works">
    <section class="page-header">
      <h1>分析原理：多智能体协作决策</h1>
      <p>TradingAgents-A 模拟真实投研团队的决策流程，多个 AI Agent 各司其职、相互辩论，最终产生投资建议。</p>
    </section>

    <section class="flow-section">
      <div class="flow-container">
        <!-- Step 1: Data -->
        <div class="flow-row">
          <div class="flow-card">
            <div class="flow-step">1</div>
            <div class="flow-icon">📡</div>
            <h3>数据采集</h3>
            <p>实时获取市场行情、公司财报、财经新闻、社交媒体情绪等多源数据</p>
          </div>
          <div class="flow-arrow">→</div>
          <div class="flow-card-group">
            <div class="flow-card small">
              <div class="flow-icon">📊</div>
              <h4>市场数据</h4>
              <p>K线、成交量、技术指标</p>
            </div>
            <div class="flow-card small">
              <div class="flow-icon">📋</div>
              <h4>基本面</h4>
              <p>财报、估值、行业对比</p>
            </div>
            <div class="flow-card small">
              <div class="flow-icon">📰</div>
              <h4>新闻舆情</h4>
              <p>财经新闻、公告、政策</p>
            </div>
            <div class="flow-card small">
              <div class="flow-icon">💬</div>
              <h4>社媒情绪</h4>
              <p>投资者情绪、舆论导向</p>
            </div>
          </div>
        </div>

        <!-- Step 2: Analysts -->
        <div class="flow-row">
          <div class="flow-card highlight">
            <div class="flow-step">2</div>
            <div class="flow-icon">🤖</div>
            <h3>分析师团队并行分析</h3>
            <p>五位专业 AI 分析师同时工作，从不同维度独立撰写分析报告</p>
          </div>
        </div>

        <div class="flow-row">
          <div class="flow-card-group analyst-group">
            <div class="flow-card analyst-card">
              <div class="flow-icon">📈</div>
              <h4>市场分析师</h4>
              <p>技术指标、价格走势、成交量分析</p>
            </div>
            <div class="flow-card analyst-card">
              <div class="flow-icon">📋</div>
              <h4>基本面分析师</h4>
              <p>估值分析、财务健康、盈利能力</p>
            </div>
            <div class="flow-card analyst-card">
              <div class="flow-icon">📰</div>
              <h4>新闻分析师</h4>
              <p>财经新闻、政策变化、事件影响</p>
            </div>
            <div class="flow-card analyst-card">
              <div class="flow-icon">💬</div>
              <h4>社交媒体分析师</h4>
              <p>投资者情绪、舆论导向、市场心理</p>
            </div>
            <div class="flow-card analyst-card">
              <div class="flow-icon">🇨🇳</div>
              <h4>中国市场分析师</h4>
              <p>A股特性、板块轮动、政策面分析</p>
            </div>
          </div>
        </div>

        <!-- Step 3: Manager -->
        <div class="flow-row">
          <div class="flow-card">
            <div class="flow-step">3</div>
            <div class="flow-icon">👔</div>
            <h3>研究经理汇总分派</h3>
            <p>汇总所有分析报告，识别关键论点与分歧点，分派给多空研究员</p>
          </div>
        </div>

        <!-- Step 4: Debate -->
        <div class="flow-row">
          <div class="flow-card-group debate-group">
            <div class="flow-card bullish">
              <div class="flow-icon">🐂</div>
              <h4>看多研究员</h4>
              <p>寻找上涨逻辑</p>
            </div>
            <div class="flow-card bearish">
              <div class="flow-icon">🐻</div>
              <h4>看空研究员</h4>
              <p>揭示下行风险</p>
            </div>
            <div class="flow-card neutral">
              <div class="flow-icon">🕊️</div>
              <h4>中性研究员</h4>
              <p>平衡多空视角</p>
            </div>
          </div>
          <div class="flow-label">多轮辩论，批判性思维碰撞</div>
        </div>

        <!-- Step 5: Decision -->
        <div class="flow-row">
          <div class="flow-card decision">
            <div class="flow-step">5</div>
            <div class="flow-icon">🎯</div>
            <h3>交易员最终决策</h3>
            <p>综合辩论结果，结合风险管理，输出明确的买入/卖出/持有建议</p>
          </div>
        </div>
      </div>
    </section>

    <section class="cta-section">
      <h2>想亲自体验这个流程？</h2>
      <p>注册即送 500 点体验金，零成本开始你的第一次 AI 分析。</p>
      <router-link to="/register" class="cta-primary">
        免费注册
        <el-icon><ArrowRight /></el-icon>
      </router-link>
    </section>
  </div>
</template>

<script setup lang="ts">
import { ArrowRight } from '@element-plus/icons-vue'
</script>

<style lang="scss" scoped>
.page-header {
  text-align: center;
  padding: 60px 24px 40px;
  background: linear-gradient(135deg, #f0f4ff, #f5f3ff);

  h1 {
    font-size: 36px;
    font-weight: 800;
    margin: 0 0 16px 0;
  }

  p {
    font-size: 16px;
    color: var(--el-text-color-secondary);
    max-width: 600px;
    margin: 0 auto;
  }
}

.flow-section {
  padding: 60px 24px;
}

.flow-container {
  max-width: 900px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.flow-row {
  display: flex;
  align-items: center;
  gap: 16px;
  justify-content: center;
  flex-wrap: wrap;
}

.flow-card {
  background: #fff;
  border: 1px solid var(--el-border-color-lighter);
  padding: 24px;
  text-align: center;
  min-width: 200px;
  transition: all 0.3s;

  &:hover {
    border-color: var(--el-color-primary-light-5);
    box-shadow: 0 4px 16px rgba(0,0,0,0.05);
  }

  &.highlight { border-color: var(--el-color-primary-light-5); background: var(--el-color-primary-light-9); }
  &.decision { border-color: #67c23a; background: #f0f9eb; }
  &.bullish { border-left: 3px solid #e6a23c; }
  &.bearish { border-left: 3px solid #f56c6c; }
  &.neutral { border-left: 3px solid #409eff; }
  &.small { min-width: 140px; padding: 16px; }

  .flow-step {
    width: 28px;
    height: 28px;
    border-radius: 50%;
    background: var(--el-color-primary);
    color: #fff;
    font-size: 14px;
    font-weight: 700;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    margin-bottom: 8px;
  }

  .flow-icon { font-size: 32px; margin-bottom: 8px; }

  h3 { font-size: 17px; font-weight: 600; margin: 0 0 8px 0; }
  h4 { font-size: 14px; font-weight: 600; margin: 0 0 4px 0; }
  p { font-size: 13px; color: var(--el-text-color-secondary); margin: 0; line-height: 1.5; }
}

.analyst-group {
  margin-top: 0;
}

.analyst-card {
  border-top: 3px solid var(--el-color-primary-light-3);
  min-width: 150px;
  flex: 1;
}

.flow-card-group {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
  justify-content: center;

  &.debate-group { gap: 16px; }
}

.flow-arrow {
  font-size: 28px;
  color: var(--el-color-primary);
  font-weight: 700;
}

.flow-label {
  text-align: center;
  font-size: 14px;
  color: var(--el-text-color-secondary);
  font-style: italic;
  width: 100%;
  margin-top: 8px;
}

.cta-section {
  text-align: center;
  padding: 60px 24px;
  background: linear-gradient(135deg, #f0f4ff, #f5f3ff);

  h2 { font-size: 28px; font-weight: 700; margin: 0 0 12px 0; }
  p { color: var(--el-text-color-secondary); margin: 0 0 24px 0; }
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
  &:hover { opacity: 0.9; }
}

@media (max-width: 768px) {
  .page-header h1 { font-size: 26px; }
  .flow-row { flex-direction: column; }
  .flow-arrow { transform: rotate(90deg); }
}
</style>
