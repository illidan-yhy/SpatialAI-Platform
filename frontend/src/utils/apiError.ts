export function formatApiDetail(detail: unknown): string | undefined {
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail.map(formatApiDetail).filter(Boolean).join('；') || undefined
  }
  if (!detail || typeof detail !== 'object') return undefined
  const data = detail as Record<string, unknown>
  const message = typeof data.message === 'string' ? data.message
    : typeof data.msg === 'string' ? data.msg : ''
  if (typeof data.required_points === 'number' && typeof data.available_points === 'number') {
    const shortfall = typeof data.shortfall === 'number'
      ? data.shortfall : Math.max(0, data.required_points - data.available_points)
    return `${message || '积分不足'}：需要 ${data.required_points} 积分，可用 ${data.available_points} 积分，还差 ${shortfall} 积分`
  }
  return message || undefined
}
