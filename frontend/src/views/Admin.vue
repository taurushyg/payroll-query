<template>
  <div class="page-container">
    <el-container>
      <el-header class="header">
        <h3>管理后台</h3>
        <div class="header-right">
          <el-button size="small" @click="$router.push('/')">返回查询</el-button>
          <el-button type="danger" size="small" @click="handleLogout">退出</el-button>
        </div>
      </el-header>
      <el-main>
        <el-tabs v-model="activeTab">
          <!-- 上传 Excel -->
          <el-tab-pane label="工资数据导入" name="upload">
            <el-card>
              <el-upload
                ref="uploadRef"
                :auto-upload="false"
                :limit="1"
                accept=".xlsx,.xls"
                :on-change="handleFileChange"
              >
                <template #trigger>
                  <el-button type="primary">选择 Excel 文件</el-button>
                </template>
                <el-button
                  class="ml-3"
                  type="success"
                  @click="handleUpload"
                  :loading="uploading"
                  style="margin-left: 12px"
                >
                  上传并导入
                </el-button>
                <el-button type="info" @click="downloadTemplate" style="margin-left: 12px">
                  下载模板
                </el-button>
                <template #tip>
                  <div class="el-upload__tip">
                    支持 .xlsx 格式，表头需包含：工号、姓名、部门、基本工资、绩效奖金、社保扣除、实发工资、月份
                  </div>
                </template>
              </el-upload>
            </el-card>
          </el-tab-pane>

          <!-- 用户管理 -->
          <el-tab-pane label="用户管理" name="users">
            <el-card>
              <div style="margin-bottom: 16px; display: flex; justify-content: space-between">
                <h4 style="margin: 0">用户列表</h4>
                <el-button type="primary" size="small" @click="showAddDialog">新增用户</el-button>
              </div>
              <el-table :data="users" stripe border>
                <el-table-column prop="employee_id" label="工号" width="120" />
                <el-table-column prop="name" label="姓名" width="120" />
                <el-table-column prop="department" label="部门" width="120" />
                <el-table-column prop="role" label="角色" width="80">
                  <template #default="{ row }">
                    <el-tag :type="row.role === 'admin' ? 'danger' : 'info'" size="small">
                      {{ row.role === "admin" ? "管理员" : "普通用户" }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column prop="created_at" label="创建时间" width="180" />
                <el-table-column label="操作" width="200">
                  <template #default="{ row }">
                    <el-button size="small" @click="showEditDialog(row)">编辑</el-button>
                    <el-button size="small" type="warning" @click="resetPassword(row)">重置密码</el-button>
                    <el-button size="small" type="danger" @click="handleDelete(row)">删除</el-button>
                  </template>
                </el-table-column>
              </el-table>
            </el-card>
          </el-tab-pane>
        </el-tabs>

        <!-- 新增/编辑用户弹窗 -->
        <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑用户' : '新增用户'" width="450px">
          <el-form :model="userForm" label-width="80px">
            <el-form-item label="工号">
              <el-input v-model="userForm.employee_id" :disabled="isEdit" />
            </el-form-item>
            <el-form-item label="姓名">
              <el-input v-model="userForm.name" />
            </el-form-item>
            <el-form-item label="部门">
              <el-input v-model="userForm.department" />
            </el-form-item>
            <el-form-item label="角色">
              <el-select v-model="userForm.role">
                <el-option label="普通用户" value="user" />
                <el-option label="管理员" value="admin" />
              </el-select>
            </el-form-item>
            <el-form-item v-if="!isEdit" label="密码">
              <el-input v-model="userForm.password" type="password" show-password />
            </el-form-item>
          </el-form>
          <template #footer>
            <el-button @click="dialogVisible = false">取消</el-button>
            <el-button type="primary" @click="handleSaveUser">保存</el-button>
          </template>
        </el-dialog>
      </el-main>
    </el-container>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { useRouter } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import { uploadExcel, getUsers, createUser, updateUser, deleteUser } from "../api";

const router = useRouter();
const activeTab = ref("upload");
const uploading = ref(false);
const uploadRef = ref(null);
const file = ref(null);
const users = ref([]);
const dialogVisible = ref(false);
const isEdit = ref(false);
const editingId = ref(null);
const userForm = ref({
  employee_id: "",
  name: "",
  department: "",
  role: "user",
  password: "",
});

const handleFileChange = (f) => {
  file.value = f.raw;
};

const downloadTemplate = () => {
  window.open("http://localhost:5001/api/template", "_blank");
};

const handleUpload = async () => {
  if (!file.value) {
    ElMessage.warning("请先选择文件");
    return;
  }
  uploading.value = true;
  try {
    const formData = new FormData();
    formData.append("file", file.value);
    const res = await uploadExcel(formData);
    ElMessage.success(res.data.msg);
    uploadRef.value?.clearFiles();
    file.value = null;
  } catch (err) {
    ElMessage.error(err.response?.data?.msg || "上传失败");
  } finally {
    uploading.value = false;
  }
};

const fetchUsers = async () => {
  try {
    const res = await getUsers();
    users.value = res.data.data;
  } catch (err) {
    ElMessage.error("获取用户列表失败");
  }
};

const showAddDialog = () => {
  isEdit.value = false;
  editingId.value = null;
  userForm.value = { employee_id: "", name: "", department: "", role: "user", password: "" };
  dialogVisible.value = true;
};

const showEditDialog = (row) => {
  isEdit.value = true;
  editingId.value = row.id;
  userForm.value = {
    employee_id: row.employee_id,
    name: row.name,
    department: row.department,
    role: row.role,
    password: "",
  };
  dialogVisible.value = true;
};

const handleSaveUser = async () => {
  try {
    if (isEdit.value) {
      const data = { name: userForm.value.name, department: userForm.value.department, role: userForm.value.role };
      await updateUser(editingId.value, data);
      ElMessage.success("更新成功");
    } else {
      await createUser(userForm.value);
      ElMessage.success("创建成功");
    }
    dialogVisible.value = false;
    fetchUsers();
  } catch (err) {
    ElMessage.error(err.response?.data?.msg || "操作失败");
  }
};

const resetPassword = async (row) => {
  try {
    await ElMessageBox.prompt("请输入新密码", "重置密码", {
      confirmButtonText: "确定",
      cancelButtonText: "取消",
      inputPattern: /.+/,
      inputErrorMessage: "密码不能为空",
    }).then(async ({ value }) => {
      await updateUser(row.id, { password: value });
      ElMessage.success("密码已重置");
    });
  } catch {
    // 用户取消
  }
};

const handleDelete = async (row) => {
  try {
    await ElMessageBox.confirm(`确定删除用户 ${row.name}？`, "提示", {
      type: "warning",
    });
    await deleteUser(row.id);
    ElMessage.success("删除成功");
    fetchUsers();
  } catch {
    // 用户取消
  }
};

const handleLogout = () => {
  localStorage.removeItem("token");
  localStorage.removeItem("user");
  router.push("/login");
};

onMounted(fetchUsers);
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
