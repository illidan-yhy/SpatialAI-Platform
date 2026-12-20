import { request } from './request'
import type { DiseaseOption, PanelOption } from '@/types/api'

export function getDiseases() {
  return request<DiseaseOption[]>('/metadata/diseases')
}

export function getPanels() {
  return request<PanelOption[]>('/metadata/panels')
}
