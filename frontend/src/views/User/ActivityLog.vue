<template>
  <div class="activity-log">
    <div class="page-header">
      <h2>使用记录</h2>
    </div>

    <!-- 统计卡片 -->
    <el-row :gutter="16" class="stats-row">
      <el-col :xs="24" :sm="8">
        <el-card shadow="hover">
          <div class="stat-item">
            <span class="stat-label">总操作次数</span>
            <span class="stat-value">{{ stats.total_activities }}</span>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="8">
        <el-card shadow="hover">
          <div class="stat-item">
            <span class="stat-label">本月操作次数</span>
            <span class="stat-value">{{ stats.this_month_activities }}</span>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="8">
        <el-card shadow="hover">
          <div class="stat-item">
            <span class="stat-label">最近操作时间</span>
            <span class="stat-value small">{{ stats.last_activity_time ? formatTime(stats.last_activity_time) : '暂无' }}</span>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 筛选栏 -->
    <el-card class="filter-card">
      <div class="filter-row">
        <el-date-picker
          v-model="dateRange"
          type="daterange"
          range-separator="至"
          start-placeholder="开始日期"
          end-placeholder="结束日期"
          value-format="YYYY-MM-DD"
          style="width: 260px"
          @change="handleSearch"
        />
        <el-select v-model="filterType" placeholder="行为类型" clearable style="width: 160px" @change="handleSearch">
          <el-option
            v-for="item in typeOptions"
            :key="item.value"
            :label="item.label"
            :value="item.value"
          />
        </el-select>
      </div>
    </el-card>

    <!-- 使用记录列表 -->
    <el-card>
      <el-table :data="activities" v-loading="loading" stripe style="width: 100%">
        <el-table-column prop="action" label="行为描述" min-width="250" show-overflow-tooltip />
        <el-table-column prop="ip_address" label="IP地址" width="150" />
        <el-table-column prop="ip_region_str" label="IP归属地" width="140" />
        <el-table-column prop="created_at" label="操作时间" width="180">
          <template #default="{ row }">
            {{ formatTime(row.created_at) }}
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-wrapper">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :total="total"
          :page-sizes="[20, 30, 50]"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="loadData"
          @current-change="loadData"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { userActivityApi, type UserActivityItem } from '@/api/userActivity'

const loading = ref(false)
const activities = ref<UserActivityItem[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const dateRange = ref<[string, string] | null>(null)
const filterType = ref('')

const stats = reactive({
  total_activities: 0,
  this_month_activities: 0,
  last_activity_time: null as string | null,
})

const typeOptions = [
  { label: '用户登录', value: 'LOGIN' },
  { label: '退出登录', value: 'LOGOUT' },
  { label: '单股分析', value: 'SINGLE_ANALYSIS' },
  { label: '批量分析', value: 'BATCH_ANALYSIS' },
  { label: '股票筛选', value: 'SCREENING' },
  { label: '添加自选股', value: 'FAVORITE_ADD' },
  { label: '删除自选股', value: 'FAVORITE_DELETE' },
  { label: '模拟买入', value: 'PAPER_BUY' },
  { label: '模拟卖出', value: 'PAPER_SELL' },
  { label: '查看报告', value: 'REPORT_VIEW' },
]

const formatTime = (t: string) => {
  if (!t) return ''
  return new Date(t).toLocaleString('zh-CN')
}

const loadData = async () => {
  try {
    loading.value = true
    const params: any = { page: page.value, page_size: pageSize.value }
    if (dateRange.value) {
      params.date_from = dateRange.value[0]
      params.date_to = dateRange.value[1]
    }
    if (filterType.value) {
      params.activity_type = filterType.value
    }
    const res = await userActivityApi.getMyActivities(params)
    if (res.success) {
      activities.value = res.data.items
      total.value = res.data.total
    }
  } catch (error) {
    console.error('加载使用记录失败:', error)
  } finally {
    loading.value = false
  }
}

const loadStats = async () => {
  try {
    const res = await userActivityApi.getMyStats()
    if (res.success) {
      Object.assign(stats, res.data)
    }
  } catch (error) {
    console.error('加载统计失败:', error)
  }
}

const handleSearch = () => {
  page.value = 1
  loadData()
}

onMounted(() => {
  loadData()
  loadStats()
})
</script>

<style scoped lang="scss">
.activity-log {
  max-width: 1200px;
  margin: 0 auto;
}

.page-header {
  margin-bottom: 20px;

  h2 {
    margin: 0;
    font-size: 20px;
    font-weight: 600;
  }
}

.stats-row {
  margin-bottom: 16px;
}

.stat-item {
  display: flex;
  flex-direction: column;
  gap: 8px;

  .stat-label {
    font-size: 13px;
    color: var(--el-text-color-secondary);
  }

  .stat-value {
    font-size: 24px;
    font-weight: 700;
    color: var(--el-text-color-primary);

    &.small {
      font-size: 14px;
      font-weight: 500;
    }
  }
}

.filter-card {
  margin-bottom: 16px;

  .filter-row {
    display: flex;
    gap: 12px;
    flex-wrap: wrap;
  }
}

.pagination-wrapper {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}
</style>
