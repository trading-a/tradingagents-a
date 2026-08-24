<template>
  <el-breadcrumb separator="/" class="breadcrumb">
    <el-breadcrumb-item
      v-for="item in breadcrumbList"
      :key="item.path"
      :to="item.path"
    >
      {{ item.title }}
    </el-breadcrumb-item>
  </el-breadcrumb>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()

const breadcrumbList = computed(() => {
  const matched = route.matched.filter(item => item.meta && item.meta.title)
  
  const breadcrumbs = matched.map(item => ({
    path: item.path,
    title: item.meta.title as string
  }))

  // 去掉连续重复的标题（父路由和子路由 index 页标题相同时只保留一个）
  return breadcrumbs.filter((item, index, arr) =>
    index === 0 || item.title !== arr[index - 1].title
  )
})
</script>

<style lang="scss" scoped>
.breadcrumb {
  font-size: 14px;
}
</style>
