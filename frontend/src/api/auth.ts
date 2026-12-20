import { request } from './request'
import type { CaptchaResponse, LoginResponse, UserResponse } from '@/types/api'

export function getCaptcha() {
  return request<CaptchaResponse>('/auth/captcha')
}

export function login(username: string, password: string, captchaId: string, captchaCode: string) {
  return request<LoginResponse>('/auth/login', {
    method: 'POST',
    body: JSON.stringify({
      username,
      password,
      captcha_id: captchaId,
      captcha_code: captchaCode,
    }),
  })
}

export function getCurrentUser() {
  return request<UserResponse>('/users/me')
}
