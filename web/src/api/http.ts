import axios from 'axios'

const http = axios.create({
  baseURL: '/',
  timeout: 180000,
})

// 请求拦截器（后续可以在这里加 token）
http.interceptors.request.use(
  (config) => {
    return config
  },
  (error) => {
    return Promise.reject(error)
  },
)

// 响应拦截器（统一处理错误）
http.interceptors.response.use(
  (response) => {
    return response
  },
  (error) => {
    console.error('请求错误：', error.message)
    return Promise.reject(error)
  },
)

export default http
