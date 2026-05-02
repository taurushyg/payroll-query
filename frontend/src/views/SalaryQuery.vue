<template>
  <div class="page-container">
    <el-container>
      <el-header class="header">
        <h3>工资查询系统</h3>
        <div class="header-right">
          <span>{{ user.name }}（{{ user.employee_id }}）</span>
          <el-button v-if="user.role === 'admin'" type="warning" size="small" @click="$router.push('/admin')">
            管理后台
          </el-button>
          <el-button type="danger" size="small" @click="handleLogout">退出</el-button>
        </div>
      </el-header>
      <el-main>
        <el-card>
          <div style="display: flex; align-items: center; margin-bottom: 16px">
            <span style="margin-right: 8px">选择月份：</span>
            <el-date-picker
              v-model="selectedMonth"
              type="month"
              placeholder="全部月份"
              format="YYYY年MM月"
              value-format="YYYY-MM"
              clearable
              @change="fetchSalary"
            />
            <el-button style="margin-left: 12px" @click="fetchSalary">查询</el-button>
          </div>
          <SalaryTable :data="salaries" />
          <el-empty v-if="!salaries.length && !loading" description="暂无工资数据" />
        </el-card>
      </el-main>
    </el-container>

    <!-- 强制修改密码弹窗 -->
    <el-dialog
      v-model="showPasswordDialog"
      title="首次登录，请修改密码"
      width="400px"
      :close-on-click-modal="false"
      :close-on-press-escape="false"
      :show-close="false"
    >
      <el-form :model="pwdForm" label-width="80px">
        <el-form-item label="新密码">
          <el-input v-model="pwdForm.new_password" type="password" show-password placeholder="请输入新密码" />
        </el-form-item>
        <el-form-item label="确认密码">
          <el-input v-model="pwdForm.confirm_password" type="password" show-password placeholder="请再次输入新密码" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button type="primary" @click="handleChangePassword" :loading="pwdLoading">确认修改</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import { getSalary, changePassword } from "../api";
import SalaryTable from "../components/SalaryTable.vue";

const router = useRouter();
const user = ref(JSON.parse(localStorage.getItem("user") || "{}"));
const salaries = ref([]);
const selectedMonth = ref("");
const loading = ref(false);

// 强制改密相关
const showPasswordDialog = ref(false);
const pwdLoading = ref(false);
const pwdForm = ref({ new_password: "", confirm_password: "" });

const checkMustChangePassword = () => {
  if (user.value.must_change_password) {
    showPasswordDialog.value = true;
  }
};

const handleChangePassword = async () => {
  if (!pwdForm.value.new_password) {
    ElMessage.warning("请输入新密码");
    return;
  }
  if (pwdForm.value.new_password !== pwdForm.value.confirm_password) {
    ElMessage.warning("两次密码不一致");
    return;
  }
  if (pwdForm.value.new_password.length < 4) {
    ElMessage.warning("密码长度不能少于4位");
    return;
  }
  pwdLoading.value = true;
  try {
    await changePassword({ new_password: pwdForm.value.new_password });
    ElMessage.success("密码修改成功");
    showPasswordDialog.value = false;
    // 更新本地用户信息
    user.value.must_change_password = false;
    localStorage.setItem("user", JSON.stringify(user.value));
  } catch (err) {
    ElMessage.error(err.response?.data?.msg || "修改失败");
  } finally {
    pwdLoading.value = false;
  }
};

const fetchSalary = async () => {
  if (user.value.must_change_password) return;
  loading.value = true;
  try {
    const params = {};
    if (selectedMonth.value) params.month = selectedMonth.value;
    const res = await getSalary(params);
    salaries.value = res.data.data;
  } catch (err) {
    ElMessage.error(err.response?.data?.msg || "查询失败");
  } finally {
    loading.value = false;
  }
};

const handleLogout = () => {
  localStorage.removeItem("token");
  localStorage.removeItem("user");
  router.push("/login");
};

onMounted(() => {
  checkMustChangePassword();
  if (!user.value.must_change_password) {
    fetchSalary();
  }
});
</script>

<style scoped>
.page-container {
  min-height: 100vh;
  background: #f5f5f5;
}
.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: #fff;
  border-bottom: 1px solid #e8e8e8;
  padding: 0 20px;
}
.header-right {
  display: flex;
  align-items: center;
  gap: 12px;
}
</style>
