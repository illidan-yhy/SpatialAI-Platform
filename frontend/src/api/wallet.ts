import { request } from './request'
import type { PageData, WalletResponse, WalletTransactionResponse } from '@/types/api'

export function getWallet() {
  return request<WalletResponse>('/wallet')
}

export function getTransactions(page = 1, pageSize = 20) {
  return request<PageData<WalletTransactionResponse>>(`/wallet/transactions?page=${page}&page_size=${pageSize}`)
}

export function getUserWallet(userId: number) {
  return request<WalletResponse>(`/admin/users/${userId}/wallet`)
}

export function adjustUserWallet(userId: number, points: number, reason: string) {
  return request<WalletResponse>(`/admin/users/${userId}/wallet/adjust`, {
    method: 'POST',
    body: JSON.stringify({ points, reason }),
  })
}
