<template>
  <div class="papers-page">
    <section class="page-header">
      <h1>相关论文与研究</h1>
      <p>TradingAgents 是由 UCLA（加州大学洛杉矶分校）、MIT（麻省理工学院）和 Tauric Research 联合开发的多智能体大语言模型金融交易框架。</p>
    </section>

    <section class="papers-content">
      <div class="featured-paper">
        <div class="paper-badge">Featured</div>
        <h2>TradingAgents: Multi-Agents LLM Financial Trading Framework</h2>
        <div class="paper-meta">
          <span class="meta-item">
            <el-icon><User /></el-icon>
            Yijia Xiao, Edward Sun, et al.
          </span>
          <span class="meta-item">
            <el-icon><OfficeBuilding /></el-icon>
            University of Southern California
          </span>
          <span class="meta-item">
            <el-icon><Clock /></el-icon>
            2024
          </span>
        </div>
        <p class="paper-abstract">
          TradingAgents 是一个基于大语言模型的多智能体交易框架。该框架模拟了真实交易公司的层级结构，
          包含专业分析师、研究员和交易员等多个角色。通过多智能体协作和辩论机制，框架能够从市场数据、
          基本面、新闻和社交媒体等多维度信息中综合研判，生成可解释的交易决策。实验表明，
          TradingAgents 在多个市场环境下展现出优于单一 LLM 基线方法的决策质量。
        </p>
        <div class="paper-actions">
          <a href="https://arxiv.org/abs/2412.20138" target="_blank" rel="noopener" class="paper-link">
            <el-icon><Link /></el-icon> arXiv: 2412.20138
          </a>
          <a :href="pdfUrl" class="paper-link">
            <el-icon><Download /></el-icon> PDF 下载
          </a>
        </div>
      </div>

      <div class="more-papers">
        <div class="chinese-paper-card">
          <div class="paper-badge secondary">中文版</div>
          <h3>TradingAgents: 多智能体大语言模型金融交易框架</h3>
          <p class="paper-meta">中文翻译版 · 在线阅读</p>
          <p class="paper-desc">
            本文为 TradingAgents 论文的完整中文翻译版，详细阐述了多智能体 LLM 框架在金融交易中的架构设计、
            实验设置与性能评估，适合中文读者深入了解该框架的理论基础与实践价值。
          </p>
          <router-link to="/papers/chinese" class="paper-link">
            <el-icon><Reading /></el-icon> 在线阅读
          </router-link>
        </div>

        <h3>更多研究</h3>
        <p class="coming-soon">更多相关论文将在后续版本中持续更新。</p>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { User, OfficeBuilding, Clock, Link, Download, Reading } from '@element-plus/icons-vue'

const pdfUrl = '/paper/TradingAgents_paper.pdf'
</script>

<style lang="scss" scoped>
.page-header {
  text-align: center;
  padding: 60px 24px 40px;
  background: linear-gradient(135deg, #f0f4ff, #f5f3ff);

  h1 { font-size: 36px; font-weight: 800; margin: 0 0 12px 0; }
  p { font-size: 16px; color: var(--el-text-color-secondary); margin: 0; }
}

.papers-content {
  max-width: 900px;
  margin: 0 auto;
  padding: 48px 24px 80px;
}

.featured-paper {
  position: relative;
  background: #fff;
  border: 1px solid var(--el-border-color-lighter);
  padding: 40px;
  margin-bottom: 40px;
  box-shadow: 0 4px 20px rgba(0,0,0,0.04);

  .paper-badge {
    position: absolute;
    top: -12px;
    left: 32px;
    background: var(--el-color-primary);
    color: #fff;
    font-size: 12px;
    font-weight: 600;
    padding: 4px 14px;
    letter-spacing: 0.5px;
  }

  h2 {
    font-size: 24px;
    font-weight: 700;
    line-height: 1.4;
    margin: 0 0 20px 0;
    color: #1a1a2e;
  }

  .paper-meta {
    display: flex;
    flex-wrap: wrap;
    gap: 20px;
    margin-bottom: 20px;

    .meta-item {
      display: flex;
      align-items: center;
      gap: 6px;
      font-size: 14px;
      color: var(--el-text-color-secondary);
    }
  }

  .paper-abstract {
    font-size: 15px;
    line-height: 1.8;
    color: var(--el-text-color-regular);
    margin: 0 0 24px 0;
  }

  .paper-actions {
    display: flex;
    gap: 20px;

    .paper-link {
      display: flex;
      align-items: center;
      gap: 6px;
      padding: 10px 20px;
      background: var(--el-fill-color-light);
      color: var(--el-color-primary);
      text-decoration: none;
      font-size: 14px;
      font-weight: 500;

      &:hover { background: var(--el-color-primary-light-9); }
    }
  }
}

.chinese-paper-card {
  position: relative;
  background: #fff;
  border: 1px solid var(--el-border-color-lighter);
  padding: 32px;
  margin-bottom: 32px;

  .paper-badge.secondary {
    background: #67c23a;
  }

  h3 { font-size: 20px; font-weight: 700; margin: 0 0 8px 0; }
  .paper-meta { font-size: 13px; color: var(--el-text-color-placeholder); margin: 0 0 12px 0; }
  .paper-desc { font-size: 14px; line-height: 1.7; color: var(--el-text-color-regular); margin: 0 0 20px 0; }

  .paper-link {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 10px 20px;
    background: var(--el-color-primary-light-9);
    color: var(--el-color-primary);
    text-decoration: none;
    font-size: 14px;
    font-weight: 500;

    &:hover { background: var(--el-color-primary-light-7); }
  }
}

.more-papers {
  h3 { font-size: 20px; font-weight: 600; margin: 0 0 12px 0; }

  .coming-soon {
    color: var(--el-text-color-placeholder);
    font-style: italic;
  }
}

@media (max-width: 768px) {
  .featured-paper { padding: 24px; }
  .featured-paper h2 { font-size: 20px; }
  .paper-meta { flex-direction: column; gap: 8px; }
  .paper-actions { flex-direction: column; }
}
</style>
