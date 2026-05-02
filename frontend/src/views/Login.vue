<template>
  <div class="login-container">
    <el-card class="login-card">
      <template #header>
        <h2 style="margin: 0; text-align: center">工资查询系统</h2>
      </template>
      <el-form :model="form" @submit.prevent="handleLogin" label-width="80px">
        <el-form-item label="工号">
          <el-input v-model="form.employee_id" placeholder="请输入工号" />
        </el-form-item>
        <el-form-item label="密码">
          <el-input
            v-model="form.password"
            type="password"
            placeholder="请输入密码"
            show-password
          />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleLogin" :loading="loading" style="width: 100%">
            登 录
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import { login } from "../api";

const router = useRouter();
const loading = ref(false);
const form = ref({
  employee_id: "",
  password: "",
});

const handleLogin = async () => {
  if (!form.value.employee_id || !form.value.password) {
    ElMessage.warning("请输入工号和密码");
    return;
  }
  loading.value = true;
  try {
    const res = await login(form.value);
    localStorage.setItem("token", res.data.token);
    localStorage.setItem("user", JSON.stringify(res.data.user));
    ElMessage.success("登录成功");
    router.push("/");
  } catch (err) {
    ElMessage.error(err.response?.data?.msg || "登录失败");
  } finally {
    loading.value = false;
  }
};
</script>

<style scoped>
.login-container {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 100vh;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}
.login-card {
  width: 420px;
  border-radius: 8px;
}
</style>
