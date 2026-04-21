import axios from 'axios'

const http = axios.create({
  baseURL: '/',
  timeout: 180000,
})

// 请求拦截器（后续可以在这里加 token）
http.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('access_token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  },
)

// 响应拦截器（统一处理错误）
http.interceptors.response.use(
  (response) => {
    // 检查是否有新令牌
    const newToken = response.headers['x-refresh-token']
    if (newToken) localStorage.setItem('access_token', newToken)

    return response
  },

  (error) => {
    if (error.response && error.response.status === 401) {
      // Token 过期或无效，跳转到登录页
      localStorage.removeItem('access_token')
      // window.location.href = '/login' // 登录页在根路径
    }

    console.error('请求错误：', error.message)

    return Promise.reject(error)
  },
)

export default http
