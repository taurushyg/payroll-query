import axios from "axios";

const api = axios.create({
  baseURL: "http://localhost:5001/api",
  timeout: 30000,
});

// 请求拦截 - 自动带 token
api.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// 响应拦截 - 处理 401
api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response && err.response.status === 401) {
      localStorage.removeItem("token");
      localStorage.removeItem("user");
      window.location.href = "/#/login";
    }
    return Promise.reject(err);
  }
);

// 登录
export const login = (data) => api.post("/login", data);

// 工资查询
export const getSalary = (params) => api.get("/salary", { params });

// 修改密码
export const changePassword = (data) => api.post("/change-password", data);

// 管理员 - 上传 Excel
export const uploadExcel = (formData) =>
  api.post("/admin/upload", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });

// 管理员 - 用户管理
export const getUsers = () => api.get("/admin/users");
export const createUser = (data) => api.post("/admin/users", data);
export const updateUser = (id, data) => api.put(`/admin/users/${id}`, data);
export const deleteUser = (id) => api.delete(`/admin/users/${id}`);

export default api;
