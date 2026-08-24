<template>
  <div class="chinese-paper-page">
    <div class="paper-container" v-loading="loading">
      <div class="markdown-body" v-html="renderedContent"></div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { marked } from 'marked'

const loading = ref(true)
const renderedContent = ref('')

onMounted(async () => {
  try {
    const res = await fetch('/paper/TradingAgents_论文中文版.md')
    if (res.ok) {
      const text = await res.text()
      renderedContent.value = marked.parse(text, { breaks: true }) as string
    } else {
      renderedContent.value = '<p>论文加载失败，请稍后重试。</p>'
    }
  } catch {
    renderedContent.value = '<p>论文加载失败，请稍后重试。</p>'
  } finally {
    loading.value = false
  }
})
</script>

<style lang="scss" scoped>
.chinese-paper-page {
  max-width: 900px;
  margin: 0 auto;
  padding: 48px 24px 80px;
}

.markdown-body {
  font-size: 15px;
  line-height: 1.85;
  color: var(--el-text-color-primary);

  :deep(h1) {
    font-size: 28px;
    font-weight: 800;
    margin: 0 0 24px 0;
    padding-bottom: 12px;
    border-bottom: 2px solid var(--el-border-color-light);
  }

  :deep(h2) {
    font-size: 22px;
    font-weight: 700;
    margin: 40px 0 16px 0;
  }

  :deep(h3) {
    font-size: 18px;
    font-weight: 600;
    margin: 28px 0 12px 0;
  }

  :deep(p) {
    margin: 0 0 16px 0;
  }

  :deep(ul), :deep(ol) {
    padding-left: 24px;
    margin: 0 0 16px 0;
  }

  :deep(li) {
    margin-bottom: 6px;
  }

  :deep(blockquote) {
    border-left: 4px solid var(--el-color-primary);
    padding: 8px 16px;
    margin: 16px 0;
    background: var(--el-color-primary-light-9);
  }

  :deep(code) {
    background: var(--el-fill-color-light);
    padding: 2px 6px;
    font-size: 13px;
  }

  :deep(pre) {
    background: #1a1a2e;
    color: #e0e0e0;
    padding: 16px;
    overflow-x: auto;

    code {
      background: transparent;
      color: inherit;
      padding: 0;
    }
  }

  :deep(hr) {
    border: none;
    border-top: 1px solid var(--el-border-color-light);
    margin: 32px 0;
  }

  :deep(strong) {
    font-weight: 700;
    color: var(--el-text-color-primary);
  }

  :deep(table) {
    width: 100%;
    border-collapse: collapse;
    margin: 16px 0;

    th, td {
      border: 1px solid var(--el-border-color);
      padding: 10px 14px;
      text-align: left;
    }

    th {
      background: var(--el-fill-color-light);
      font-weight: 600;
    }
  }
}

@media (max-width: 768px) {
  .chinese-paper-page {
    padding: 24px 16px 48px;
  }

  .markdown-body {
    font-size: 14px;

    :deep(h1) { font-size: 22px; }
    :deep(h2) { font-size: 18px; }
  }
}
</style>
