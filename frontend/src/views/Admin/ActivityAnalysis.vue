<template>
  <div class="activity-analysis">
    <el-tabs v-model="activeTab">
      <!-- 标签页1：行为日志 -->
      <el-tab-pane label="行为日志" name="logs">
        <el-card class="filter-card">
          <div class="filter-row">
            <el-input v-model="filters.keyword" placeholder="搜索行为描述" clearable style="width: 200px" @change="searchLogs" />
            <el-input v-model="filters.username" placeholder="用户名" clearable style="width: 150px" @change="searchLogs" />
            <el-select v-model="filters.activity_type" placeholder="行为类型" clearable style="width: 150px" @change="searchLogs">
              <el-option v-for="t in typeOptions" :key="t.value" :label="t.label" :value="t.value" />
            </el-select>
            <el-date-picker
              v-model="filters.dateRange"
              type="daterange"
              range-separator="至"
              start-placeholder="开始"
              end-placeholder="结束"
              value-format="YYYY-MM-DD"
              style="width: 240px"
              @change="searchLogs"
            />
            <el-button :icon="Download" @click="exportCsv">导出CSV</el-button>
            <el-button :icon="Delete" type="danger" plain @click="showClearDialog = true">清除数据</el-button>
          </div>
        </el-card>

        <el-card>
          <el-table :data="logs" v-loading="loading" stripe style="width: 100%">
            <el-table-column prop="user_id" label="用户ID" width="200" show-overflow-tooltip />
            <el-table-column prop="username" label="用户名" width="120" />
            <el-table-column prop="activity_type_name" label="行为类型" width="100" />
            <el-table-column prop="action" label="行为描述" min-width="200" show-overflow-tooltip />
            <el-table-column prop="ip_address" label="IP" width="140" />
            <el-table-column label="归属地" width="140">
              <template #default="{ row }">
                {{ row.ip_region?.province }}{{ row.ip_region?.city }}
              </template>
            </el-table-column>
            <el-table-column prop="created_at" label="时间" width="170">
              <template #default="{ row }">
                {{ new Date(row.created_at).toLocaleString('zh-CN') }}
              </template>
            </el-table-column>
          </el-table>

          <div class="pagination-wrapper">
            <el-pagination
              v-model:current-page="filters.page"
              v-model:page-size="filters.page_size"
              :total="logTotal"
              :page-sizes="[20, 50, 100]"
              layout="total, sizes, prev, pager, next, jumper"
              @size-change="loadLogs"
              @current-change="loadLogs"
            />
          </div>
        </el-card>
      </el-tab-pane>

      <!-- 标签页2：统计分析 -->
      <el-tab-pane label="统计分析" name="stats">
        <el-row :gutter="16">
          <el-col :xs="24" :lg="12">
            <el-card>
              <template #header><span class="card-title">行为类型分布</span></template>
              <div ref="pieChartRef" style="height: 350px"></div>
            </el-card>
          </el-col>
          <el-col :xs="24" :lg="12">
            <el-card>
              <template #header><span class="card-title">每日活跃趋势</span></template>
              <div ref="lineChartRef" style="height: 350px"></div>
            </el-card>
          </el-col>
        </el-row>

        <el-row :gutter="16" style="margin-top: 16px">
          <el-col :xs="24" :lg="12">
            <el-card>
              <template #header><span class="card-title">功能使用频次排行</span></template>
              <div ref="barChartRef" style="height: 350px"></div>
            </el-card>
          </el-col>
          <el-col :xs="24" :lg="12">
            <el-card>
              <template #header><span class="card-title">热门股票 Top 20</span></template>
              <el-table :data="stockRanking" stripe size="small" max-height="350">
                <el-table-column type="index" label="#" width="50" />
                <el-table-column prop="key" label="股票代码" width="100" />
                <el-table-column prop="stock_name" label="股票名称" min-width="120" />
                <el-table-column prop="count" label="分析次数" width="100" align="right" />
              </el-table>
            </el-card>
          </el-col>
        </el-row>
      </el-tab-pane>
    </el-tabs>

    <!-- 清除数据对话框 -->
    <el-dialog v-model="showClearDialog" title="清除行为数据" width="440px" :close-on-click-modal="false">
      <p style="margin-bottom: 16px; color: var(--el-text-color-secondary);">
        请选择要清除的历史数据范围，此操作不可撤销。
      </p>
      <el-radio-group v-model="clearRange" class="clear-range-group">
        <el-radio value="week" border>清除一周前的数据</el-radio>
        <el-radio value="month" border>清除一个月前的数据</el-radio>
        <el-radio value="year" border>清除一年前的数据</el-radio>
        <el-radio value="all" border style="color: var(--el-color-danger)">清除所有数据</el-radio>
      </el-radio-group>
      <template #footer>
        <el-button @click="showClearDialog = false">取消</el-button>
        <el-button type="danger" :loading="clearLoading" @click="confirmClear">确认清除</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Download, Delete } from '@element-plus/icons-vue'
import * as echarts from 'echarts'
import { userActivityApi, type AdminActivityItem, type RankingItem } from '@/api/userActivity'

const activeTab = ref('logs')

// 日志查询
const loading = ref(false)
const logs = ref<AdminActivityItem[]>([])
const logTotal = ref(0)
const filters = reactive({
  page: 1,
  page_size: 20,
  keyword: '',
  username: '',
  activity_type: '',
  dateRange: null as [string, string] | null,
})

const typeOptions = [
  { label: '用户登录', value: 'LOGIN' },
  { label: '退出登录', value: 'LOGOUT' },
  { label: '用户注册', value: 'REGISTER' },
  { label: '单股分析', value: 'SINGLE_ANALYSIS' },
  { label: '批量分析', value: 'BATCH_ANALYSIS' },
  { label: '股票筛选', value: 'SCREENING' },
  { label: '添加自选股', value: 'FAVORITE_ADD' },
  { label: '删除自选股', value: 'FAVORITE_DELETE' },
  { label: '模拟买入', value: 'PAPER_BUY' },
  { label: '模拟卖出', value: 'PAPER_SELL' },
  { label: '查看报告', value: 'REPORT_VIEW' },
  { label: '余额充值', value: 'BALANCE_RECHARGE' },
  { label: '余额消费', value: 'BALANCE_CONSUME' },
]

const stockRanking = ref<RankingItem[]>([])

// 图表 refs
const pieChartRef = ref<HTMLElement>()
const lineChartRef = ref<HTMLElement>()
const barChartRef = ref<HTMLElement>()
let pieChart: echarts.ECharts | null = null
let lineChart: echarts.ECharts | null = null
let barChart: echarts.ECharts | null = null

const loadLogs = async () => {
  try {
    loading.value = true
    const params: any = { page: filters.page, page_size: filters.page_size }
    if (filters.keyword) params.keyword = filters.keyword
    if (filters.username) params.username = filters.username
    if (filters.activity_type) params.activity_type = filters.activity_type
    if (filters.dateRange) {
      params.date_from = filters.dateRange[0]
      params.date_to = filters.dateRange[1]
    }
    const res = await userActivityApi.getAllActivities(params)
    if (res.success) {
      logs.value = res.data.items
      logTotal.value = res.data.total
    }
  } catch (error) {
    console.error('加载日志失败:', error)
  } finally {
    loading.value = false
  }
}

const searchLogs = () => {
  filters.page = 1
  loadLogs()
}

const exportCsv = async () => {
  try {
    const params: any = {}
    if (filters.dateRange) {
      params.date_from = filters.dateRange[0]
      params.date_to = filters.dateRange[1]
    }
    if (filters.activity_type) params.activity_type = filters.activity_type
    await userActivityApi.exportCsv(params)
    ElMessage.success('导出成功')
  } catch (error) {
    ElMessage.error('导出失败')
  }
}

// 清除数据
const showClearDialog = ref(false)
const clearRange = ref<'all' | 'year' | 'month' | 'week'>('month')
const clearLoading = ref(false)

const confirmClear = async () => {
  try {
    clearLoading.value = true
    const res = await userActivityApi.clearActivities(clearRange.value)
    if (res.success) {
      ElMessage.success(res.message)
      showClearDialog.value = false
      loadLogs()
    }
  } catch (error: any) {
    ElMessage.error(error?.message || '清除失败')
  } finally {
    clearLoading.value = false
  }
}

const loadStats = async () => {
  try {
    const [statsRes, rankingRes] = await Promise.all([
      userActivityApi.getStats({ group_by: 'activity_type' }),
      userActivityApi.getRanking({ top_n: 20, ranking_type: 'stock' }),
    ])

    if (statsRes.success && pieChartRef.value) {
      const data = statsRes.data.data || []
      if (!pieChart) pieChart = echarts.init(pieChartRef.value)
      pieChart.setOption({
        tooltip: { trigger: 'item' },
        series: [{
          type: 'pie',
          radius: ['45%', '70%'],
          data: data.map((d: any) => ({ name: d.key, value: d.count })),
        }],
      })
    }

    if (rankingRes.success) {
      stockRanking.value = rankingRes.data
    }

    // 日活趋势
    const growthRes = await userActivityApi.getUserGrowth(30)
    if (growthRes.success && lineChartRef.value) {
      if (!lineChart) lineChart = echarts.init(lineChartRef.value)
      const dates = growthRes.data.map((d: any) => d.date)
      const actives = growthRes.data.map((d: any) => d.active_users)
      lineChart.setOption({
        tooltip: { trigger: 'axis' },
        xAxis: { type: 'category', data: dates, axisLabel: { rotate: 45 } },
        yAxis: { type: 'value' },
        series: [{ type: 'bar', data: actives, name: '活跃用户' }],
      })
    }

    // 功能排行
    const funcRes = await userActivityApi.getRanking({ top_n: 10, ranking_type: 'feature' })
    if (funcRes.success && barChartRef.value) {
      if (!barChart) barChart = echarts.init(barChartRef.value)
      const items = funcRes.data.reverse()
      barChart.setOption({
        tooltip: { trigger: 'axis' },
        xAxis: { type: 'value' },
        yAxis: { type: 'category', data: items.map((d: any) => d.key) },
        series: [{ type: 'bar', data: items.map((d: any) => d.count), itemStyle: { color: '#409EFF' } }],
      })
    }
  } catch (error) {
    console.error('加载统计数据失败:', error)
  }
}

const handleResize = () => {
  pieChart?.resize()
  lineChart?.resize()
  barChart?.resize()
}

onMounted(() => {
  loadLogs()
  loadStats()
  window.addEventListener('resize', handleResize)
})
</script>

<style scoped lang="scss">
.activity-analysis {
  .filter-card {
    margin-bottom: 16px;

    .filter-row {
      display: flex;
      gap: 12px;
      flex-wrap: wrap;
      align-items: center;
    }
  }

  .card-title {
    font-size: 16px;
    font-weight: 600;
  }

  .pagination-wrapper {
    display: flex;
    justify-content: flex-end;
    margin-top: 16px;
  }
}

.clear-range-group {
  display: flex;
  flex-direction: column;
  gap: 10px;

  :deep(.el-radio) {
    margin-right: 0;
    padding: 12px 16px;
  }
}
</style>
