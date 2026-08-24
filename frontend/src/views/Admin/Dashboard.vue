<template>
  <div class="admin-dashboard">
    <!-- 5张统计卡片 — flex 均分 -->
    <div class="stat-cards">
      <el-card
        v-for="card in statCards"
        :key="card.key"
        shadow="hover"
        class="stat-card"
        :body-style="{ padding: '16px' }"
      >
        <div class="stat-content">
          <div class="stat-icon" :class="card.iconClass">
            <el-icon :size="22">
              <component :is="card.icon" />
            </el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-label">{{ card.label }}</div>
            <div class="stat-value">{{ card.formatted }}</div>
          </div>
        </div>
      </el-card>
    </div>

    <!-- 用户增长趋势 — 全宽 -->
    <el-card class="section-card" shadow="hover">
      <template #header>
        <div class="section-header">
          <span class="section-title">用户增长趋势</span>
          <el-radio-group v-model="growthRange" size="small" @change="renderGrowthChart">
            <el-radio-button value="7">7天</el-radio-button>
            <el-radio-button value="30">30天</el-radio-button>
            <el-radio-button value="90">90天</el-radio-button>
          </el-radio-group>
        </div>
      </template>
      <div ref="growthChartRef" class="chart-container"></div>
    </el-card>

    <!-- 日活趋势 + 留存率表 — 均分两栏 -->
    <el-row :gutter="16" class="section-row">
      <el-col :xs="24" :lg="12">
        <el-card class="section-card" shadow="hover">
          <template #header>
            <span class="section-title">每日活跃用户</span>
          </template>
          <div ref="dailyActiveChartRef" class="chart-container"></div>
        </el-card>
      </el-col>
      <el-col :xs="24" :lg="12">
        <el-card class="section-card" shadow="hover">
          <template #header>
            <span class="section-title">留存率表</span>
          </template>
          <el-table :data="dashboard.retention_table" stripe size="small" style="width: 100%">
            <el-table-column prop="cohort" label="日期" min-width="90" />
            <el-table-column prop="users" label="用户数" min-width="60" align="right" />
            <el-table-column prop="d1" label="D1" min-width="55" align="right">
              <template #default="{ row }">{{ row.d1 ? (row.d1 * 100).toFixed(1) + '%' : '-' }}</template>
            </el-table-column>
            <el-table-column prop="d7" label="D7" min-width="55" align="right">
              <template #default="{ row }">{{ row.d7 ? (row.d7 * 100).toFixed(1) + '%' : '-' }}</template>
            </el-table-column>
            <el-table-column prop="d30" label="D30" min-width="55" align="right">
              <template #default="{ row }">{{ row.d30 ? (row.d30 * 100).toFixed(1) + '%' : '-' }}</template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>

    <!-- 用户活跃度分层 + 热门功能排行 — 均分两栏 -->
    <el-row :gutter="16" class="section-row">
      <el-col :xs="24" :lg="12">
        <el-card class="section-card" shadow="hover">
          <template #header>
            <span class="section-title">用户活跃度分层</span>
          </template>
          <div ref="segmentChartRef" class="chart-container"></div>
        </el-card>
      </el-col>
      <el-col :xs="24" :lg="12">
        <el-card class="section-card" shadow="hover">
          <template #header>
            <span class="section-title">热门功能排行</span>
          </template>
          <div ref="functionRankChartRef" class="chart-container"></div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted, nextTick } from 'vue'
import * as echarts from 'echarts'
import { UserFilled, User, CircleCheckFilled, Clock, TrendCharts } from '@element-plus/icons-vue'
import { adminApi, type AdminDashboard } from '@/api/admin'

const dashboard = ref<AdminDashboard>({
  stats: {
    total_users: 0,
    new_users_today: 0,
    active_users_7d: 0,
    active_users_30d: 0,
    retention_rate_d7: 0,
    total_topup_points: 0,
    total_consumed_points: 0,
    transaction_count: 0,
  },
  user_growth: [],
  daily_active: [],
  retention_table: [],
  activity_distribution: [],
  user_segments: { high_active: 0, medium_active: 0, low_active: 0, dormant: 0 },
  function_ranking: [],
  stock_ranking: [],
})

const statCards = computed(() => [
  { key: 'total_users', label: '总用户数', icon: UserFilled, iconClass: 'users-icon', formatted: dashboard.value.stats.total_users.toLocaleString() },
  { key: 'new_users_today', label: '今日新增', icon: User, iconClass: 'new-icon', formatted: dashboard.value.stats.new_users_today.toLocaleString() },
  { key: 'active_users_7d', label: '7日活跃', icon: CircleCheckFilled, iconClass: 'active-icon', formatted: dashboard.value.stats.active_users_7d.toLocaleString() },
  { key: 'active_users_30d', label: '30日活跃', icon: Clock, iconClass: 'active30-icon', formatted: dashboard.value.stats.active_users_30d.toLocaleString() },
  { key: 'retention_rate_d7', label: '7日留存率', icon: TrendCharts, iconClass: 'retention-icon', formatted: (dashboard.value.stats.retention_rate_d7 * 100).toFixed(1) + '%' },
])

const growthRange = ref(7)

let growthChart: echarts.ECharts | null = null
let dailyActiveChart: echarts.ECharts | null = null
let segmentChart: echarts.ECharts | null = null
let functionRankChart: echarts.ECharts | null = null

const growthChartRef = ref<HTMLDivElement | null>(null)
const dailyActiveChartRef = ref<HTMLDivElement | null>(null)
const segmentChartRef = ref<HTMLDivElement | null>(null)
const functionRankChartRef = ref<HTMLDivElement | null>(null)

function renderGrowthChart() {
  if (!growthChartRef.value) return
  if (!growthChart) growthChart = echarts.init(growthChartRef.value)

  const range = growthRange.value
  const data = dashboard.value.user_growth.slice(-range)
  const dates = data.map((d) => d.date.slice(5))

  growthChart.setOption({
    tooltip: { trigger: 'axis', axisPointer: { type: 'cross' } },
    legend: { data: ['新增用户', '活跃用户'] },
    grid: { left: '3%', right: '4%', bottom: 30, top: 40, containLabel: true },
    xAxis: { type: 'category', data: dates, axisLabel: { rotate: dates.length > 20 ? 45 : 0 } },
    yAxis: [
      { type: 'value', name: '新增用户', minInterval: 1 },
      { type: 'value', name: '活跃用户', minInterval: 1 },
    ],
    series: [
      {
        name: '新增用户', type: 'bar',
        data: data.map((d) => d.new_users),
        itemStyle: { color: '#409EFF' },
      },
      {
        name: '活跃用户', type: 'line', yAxisIndex: 1,
        data: data.map((d) => d.active_users),
        smooth: true,
        lineStyle: { color: '#67C23A', width: 2 },
        itemStyle: { color: '#67C23A' },
        areaStyle: { color: 'rgba(103, 194, 58, 0.15)' },
      },
    ],
  })
}

function renderDailyActiveChart() {
  if (!dailyActiveChartRef.value) return
  if (!dailyActiveChart) dailyActiveChart = echarts.init(dailyActiveChartRef.value)

  const data = dashboard.value.daily_active
  const dates = data.map((d) => d.date.slice(5))
  const values = data.map((d) => d.active_users)
  const ma7 = values.map((_, i) => {
    if (i < 6) return null
    const slice = values.slice(i - 6, i + 1)
    return Math.round(slice.reduce((a, b) => a + b, 0) / 7)
  })

  dailyActiveChart.setOption({
    tooltip: { trigger: 'axis', axisPointer: { type: 'cross' } },
    legend: { data: ['日活跃用户', '7日均线(MA7)'] },
    grid: { left: '3%', right: '4%', bottom: 30, top: 40, containLabel: true },
    xAxis: { type: 'category', data: dates, axisLabel: { rotate: dates.length > 20 ? 45 : 0 } },
    yAxis: { type: 'value', minInterval: 1 },
    series: [
      {
        name: '日活跃用户', type: 'bar',
        data: values,
        itemStyle: { color: '#409EFF' },
      },
      {
        name: '7日均线(MA7)', type: 'line',
        data: ma7, smooth: true,
        lineStyle: { color: '#E6A23C', width: 2 },
        itemStyle: { color: '#E6A23C' },
        connectNulls: false,
      },
    ],
  })
}

function renderSegmentChart() {
  if (!segmentChartRef.value) return
  if (!segmentChart) segmentChart = echarts.init(segmentChartRef.value)

  const segments = dashboard.value.user_segments
  const total = segments.high_active + segments.medium_active + segments.low_active + segments.dormant

  segmentChart.setOption({
    tooltip: {
      trigger: 'item',
      formatter: (params: any) => {
        const pct = total > 0 ? ((params.value / total) * 100).toFixed(1) : '0.0'
        return `${params.name}: ${params.value} (${pct}%)`
      },
    },
    legend: { bottom: 0 },
    series: [{
      type: 'pie', radius: ['45%', '70%'],
      avoidLabelOverlap: true,
      itemStyle: { borderColor: '#fff', borderWidth: 2 },
      label: { show: true, formatter: '{b}: {d}%' },
      emphasis: { label: { show: true, fontSize: 14, fontWeight: 'bold' } },
      data: [
        { value: segments.high_active, name: '高活跃', itemStyle: { color: '#67C23A' } },
        { value: segments.medium_active, name: '中活跃', itemStyle: { color: '#409EFF' } },
        { value: segments.low_active, name: '低活跃', itemStyle: { color: '#E6A23C' } },
        { value: segments.dormant, name: '沉睡', itemStyle: { color: '#909399' } },
      ],
    }],
  })
}

function renderFunctionRankChart() {
  if (!functionRankChartRef.value) return
  if (!functionRankChart) functionRankChart = echarts.init(functionRankChartRef.value)

  const data = [...dashboard.value.function_ranking].sort((a, b) => b.count - a.count).slice(0, 10)

  functionRankChart.setOption({
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    grid: { left: '3%', right: '6%', bottom: 10, top: 10, containLabel: true },
    xAxis: { type: 'value', minInterval: 1 },
    yAxis: { type: 'category', data: data.map((d) => d.key).reverse(), axisLabel: { fontSize: 12 } },
    series: [{
      type: 'bar',
      data: data.map((d) => d.count).reverse(),
      itemStyle: {
        color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [
          { offset: 0, color: '#409EFF' },
          { offset: 1, color: '#79BBFF' },
        ]),
      },
      label: { show: true, position: 'right', formatter: (params: any) => params.value },
    }],
  })
}

function disposeCharts() {
  growthChart?.dispose()
  dailyActiveChart?.dispose()
  segmentChart?.dispose()
  functionRankChart?.dispose()
  growthChart = null
  dailyActiveChart = null
  segmentChart = null
  functionRankChart = null
}

const loadDashboard = async () => {
  try {
    const res = await adminApi.getDashboard()
    if (res.success) {
      dashboard.value = res.data
      await nextTick()
      renderGrowthChart()
      renderDailyActiveChart()
      renderSegmentChart()
      renderFunctionRankChart()
    }
  } catch (error) {
    console.error('加载运营数据失败:', error)
  }
}

onMounted(() => {
  loadDashboard()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  disposeCharts()
  window.removeEventListener('resize', handleResize)
})

function handleResize() {
  growthChart?.resize()
  dailyActiveChart?.resize()
  segmentChart?.resize()
  functionRankChart?.resize()
}
</script>

<style scoped lang="scss">
// ===== 统计卡片 — flex 均分，自动换行 =====
.stat-cards {
  display: flex;
  gap: 16px;
  margin-bottom: 16px;
  flex-wrap: wrap;

  .stat-card {
    flex: 1 1 0;
    min-width: 180px;
  }
}

.stat-content {
  display: flex;
  align-items: center;
  gap: 12px;
}

.stat-icon {
  width: 44px;
  height: 44px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;

  &.users-icon    { background-color: var(--el-color-primary-light-9);  color: var(--el-color-primary); }
  &.new-icon      { background-color: var(--el-color-success-light-9);  color: var(--el-color-success); }
  &.active-icon   { background-color: var(--el-color-warning-light-9);  color: var(--el-color-warning); }
  &.active30-icon { background-color: #ecf5ff;                          color: #409eff; }
  &.retention-icon{ background-color: var(--el-color-danger-light-9);   color: var(--el-color-danger); }
}

.stat-info {
  .stat-label { font-size: 12px; color: var(--el-text-color-secondary); margin-bottom: 2px; }
  .stat-value { font-size: 22px; font-weight: 700; color: var(--el-text-color-primary); }
}

// ===== 内容板块 =====
.section-row {
  // gutter 已处理水平间距，这里统一垂直节奏
  .section-card {
    height: calc(100% - 16px);  // 抵消 el-row gutter 底部的 margin
    margin-bottom: 16px;
  }
}

.section-card {
  margin-bottom: 16px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.section-title {
  font-size: 15px;
  font-weight: 600;
}

.chart-container {
  height: 320px;
  width: 100%;
}
</style>
