<template>
  <el-table :data="data" stripe border style="width: 100%">
    <el-table-column prop="employee_id" label="工号" width="100" />
    <el-table-column prop="name" label="姓名" width="100" />
    <el-table-column prop="month" label="月份" width="100" />
    <el-table-column prop="department" label="部门" width="120" />
    <el-table-column prop="base_salary" label="基本工资" width="120">
      <template #default="{ row }">
        {{ row.base_salary?.toFixed(2) }}
      </template>
    </el-table-column>
    <el-table-column prop="bonus" label="绩效奖金" width="120">
      <template #default="{ row }">
        {{ row.bonus?.toFixed(2) }}
      </template>
    </el-table-column>
    <el-table-column prop="deduction" label="社保扣除" width="120">
      <template #default="{ row }">
        {{ row.deduction?.toFixed(2) }}
      </template>
    </el-table-column>
    <el-table-column prop="net_salary" label="实发工资" width="120">
      <template #default="{ row }">
        <span style="color: #e6a23c; font-weight: bold">
          {{ row.net_salary?.toFixed(2) }}
        </span>
      </template>
    </el-table-column>
  </el-table>
</template>

<script setup>
defineProps({
  data: { type: Array, default: () => [] },
});
</script>
