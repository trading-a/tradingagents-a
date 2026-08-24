<template>
  <div class="admin-reports">
    <el-card>
      <template #header>
        <div class="card-header">
          <span class="title">报告管理</span>
          <div class="header-actions">
            <el-input
              v-model="searchKeyword"
              placeholder="搜索股票代码/分析ID/用户ID"
              clearable
              style="width: 260px"
              :prefix-icon="Search"
              @keyup.enter="loadReports"
              @clear="loadReports"
            />
            <el-date-picker
              v-model="dateRange"
              type="daterange"
              range-separator="至"
              start-placeholder="开始日期"
              end-placeholder="结束日期"
              format="YYYY/MM/DD"
              value-format="YYYY-MM-DD"
              style="width: 260px"
              @change="loadReports"
            />
            <el-button :icon="Refresh" @click="loadReports" :loading="loading">刷新</el-button>
          </div>
        </div>
      </template>

      <el-table
        :data="reportList"
        v-loading="loading"
        stripe
        style="width: 100%"
        empty-text="暂无报告"
      >
        <el-table-column prop="stock_symbol" label="股票代码" width="110" />
        <el-table-column prop="stock_name" label="股票名称" min-width="100" show-overflow-tooltip />
        <el-table-column prop="user_id" label="用户ID" width="120" show-overflow-tooltip />
        <el-table-column prop="username" label="用户名" width="100" />
        <el-table-column prop="research_depth" label="深度" width="60" align="center" />
        <el-table-column prop="model_info" label="模型" min-width="140" show-overflow-tooltip />
        <el-table-column prop="summary" label="摘要" min-width="160" show-overflow-tooltip />
        <el-table-column prop="created_at" label="创建时间" width="170" :formatter="formatCreatedAt" />
        <el-table-column label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" size="small" link @click="openDetail(row)">查看</el-button>
            <el-popconfirm
              title="确定删除此报告？"
              confirm-button-text="删除"
              @confirm="doDelete(row)"
            >
              <template #reference>
                <el-button type="danger" size="small" link>删除</el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-wrap">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="total"
          layout="total, sizes, prev, pager, next"
          @current-change="loadReports"
          @size-change="onPageSizeChange"
        />
      </div>
    </el-card>

    <!-- 报告详情对话框 -->
    <el-dialog
      v-model="detailVisible"
      title="报告详情"
      width="1100px"
      :close-on-click-modal="false"
      top="5vh"
    >
      <div v-if="detail" class="report-detail">
        <el-descriptions :column="2" border size="small">
          <el-descriptions-item label="分析ID">{{ detail.analysis_id }}</el-descriptions-item>
          <el-descriptions-item label="用户ID">{{ detail.user_id }}</el-descriptions-item>
          <el-descriptions-item label="股票">{{ detail.stock_name }}({{ detail.stock_symbol }})</el-descriptions-item>
          <el-descriptions-item label="市场">{{ detail.market_type }}</el-descriptions-item>
          <el-descriptions-item label="模型">{{ detail.model_info }}</el-descriptions-item>
          <el-descriptions-item label="深度">{{ detail.research_depth }} 级</el-descriptions-item>
          <el-descriptions-item label="状态">{{ detail.status }}</el-descriptions-item>
          <el-descriptions-item label="置信度">{{ detail.confidence_score }}</el-descriptions-item>
          <el-descriptions-item label="风险等级">{{ detail.risk_level }}</el-descriptions-item>
          <el-descriptions-item label="Token消耗">{{ detail.tokens_used }}</el-descriptions-item>
          <el-descriptions-item label="执行时间">{{ detail.execution_time }}s</el-descriptions-item>
          <el-descriptions-item label="创建时间" :span="2">{{ detail.created_at }}</el-descriptions-item>
          <el-descriptions-item label="分析师" :span="2">{{ detail.analysts?.join(', ') || '-' }}</el-descriptions-item>
          <el-descriptions-item label="投资建议" :span="2">{{ detail.recommendation || '-' }}</el-descriptions-item>
          <el-descriptions-item label="关键点" :span="2">
            <div v-if="detail.key_points?.length">
              <el-tag v-for="(p, i) in detail.key_points" :key="i" style="margin: 2px">{{ p }}</el-tag>
            </div>
            <span v-else>-</span>
          </el-descriptions-item>
        </el-descriptions>

        <div v-if="detail.summary" style="margin-top: 16px">
          <h4>摘要</h4>
          <div class="markdown-body" v-html="renderedSummary" />
        </div>

        <div v-if="reportModules.length > 0" style="margin-top: 16px">
          <h4>报告模块</h4>
          <el-tabs type="border-card">
            <el-tab-pane v-for="mod in reportModules" :key="mod.name" :label="mod.name">
              <div class="markdown-body" v-html="mod.html" />
            </el-tab-pane>
          </el-tabs>
        </div>
      </div>
      <template #footer>
        <el-button @click="detailVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Search, Refresh } from '@element-plus/icons-vue'
import { marked } from 'marked'
import { formatDateTime } from '@/utils/datetime'
import { adminApi, type AdminReportItem, type AdminReportDetail } from '@/api/admin'

const loading = ref(false)
const reportList = ref<AdminReportItem[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const searchKeyword = ref('')
const dateRange = ref<[string, string] | null>(null)

// 详情
const detailVisible = ref(false)
const detail = ref<AdminReportDetail | null>(null)

const reportModules = computed(() => {
  if (!detail.value?.reports) return []
  return Object.entries(detail.value.reports)
    .filter(([_, content]) => typeof content === 'string' && content.trim())
    .map(([name, content]) => ({
      name,
      html: marked.parse(content as string, { breaks: true }) as string,
    }))
})

const formatCreatedAt = (_row: any, _col: any, cellValue: string) => {
  if (!cellValue) return '-'
  // strip "FIXED_" prefix if present (defensive against legacy data)
  const cleaned = String(cellValue).replace(/^FIXED_/, '')
  return formatDateTime(cleaned)
}

const renderedSummary = computed(() => {
  if (!detail.value?.summary) return ''
  return marked.parse(detail.value.summary, { breaks: true }) as string
})

const loadReports = async () => {
  try {
    loading.value = true
    const res = await adminApi.getReports({
      page: page.value,
      page_size: pageSize.value,
      search_keyword: searchKeyword.value || undefined,
      start_date: dateRange.value?.[0] || undefined,
      end_date: dateRange.value?.[1] || undefined,
    })
    if (res.success) {
      reportList.value = res.data.reports
      total.value = res.data.total
    }
  } catch (error: any) {
    ElMessage.error(error?.message || '加载失败')
  } finally {
    loading.value = false
  }
}

const onPageSizeChange = () => {
  page.value = 1
  loadReports()
}

const openDetail = async (row: AdminReportItem) => {
  try {
    const res = await adminApi.getReportDetail(row.id)
    if (res.success) {
      detail.value = res.data
      detailVisible.value = true
    }
  } catch (error: any) {
    ElMessage.error(error?.message || '获取报告详情失败')
  }
}

const doDelete = async (row: AdminReportItem) => {
  try {
    const res = await adminApi.deleteReport(row.id)
    if (res.success) {
      ElMessage.success('报告已删除')
      loadReports()
    } else {
      ElMessage.error(res.message || '删除失败')
    }
  } catch (error: any) {
    ElMessage.error(error?.message || '删除失败')
  }
}

onMounted(() => {
  loadReports()
})
</script>

<style scoped lang="scss">
.admin-reports {
  // max-width: 1300px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;

  .title {
    font-size: 16px;
    font-weight: 600;
  }

  .header-actions {
    display: flex;
    gap: 10px;
  }
}

.pagination-wrap {
  display: flex;
  justify-content: flex-end;
  align-items: center;
  margin-top: 16px;
}

.report-detail {
  h4 {
    font-size: 15px;
    font-weight: 600;
    margin-bottom: 8px;
  }

  .markdown-body {
    max-height: 400px;
    overflow-y: auto;
    padding: 12px;
    background: #f5f7fa;
    font-size: 14px;
    line-height: 1.7;
  }
}
</style>
