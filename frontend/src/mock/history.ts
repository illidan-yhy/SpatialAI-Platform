import type { HistoryRecord } from '@/types/history'

export const mockHistoryRecords: HistoryRecord[] = [


  {
    id: 'H10003',
    taskId: 'T10007',
    fileName: 'photo_03.jpg',
    fileSize: '64 MB',
    type: '图像分析',
    modelName: '分析模型 v1',
    status: 'failed',
    creator: 'user01',
    createdAt: '2026-07-20 16:20',
    duration: '0 分 30 秒',
    completedAt: '2026-07-20 16:21',
    parameters: { 分析类型: '场景识别' },
    outputDescription: '处理失败：图像格式不兼容，请转换为支持的格式后重试。',
  },
  {
    id: 'H10005',
    taskId: 'T10009',
    fileName: 'medical_scan.dcm',
    fileSize: '786 MB',
    type: '图像分析',
    modelName: '分析模型 v1',
    status: 'success',
    creator: 'user02',
    createdAt: '2026-07-19 11:15',
    duration: '4 分 10 秒',
    completedAt: '2026-07-19 11:19',
    parameters: { 分析类型: '医学影像', 输出格式: '原图 + AI 结果' },
    outputDescription:
      '医学影像分析完成，检测到 3 处异常区域，建议进一步专业诊断。分析报告已生成。',
  },
  // {
  //   id: 'H10006',
  //   taskId: 'T10010',
  //   fileName: 'satellite.tif',
  //   fileSize: '1.5 GB',
  //   type: '图像增强',
  //   modelName: '图像增强模型 v1',
  //   status: 'success',
  //   creator: 'admin',
  //   createdAt: '2026-07-18 09:00',
  //   duration: '5 分 30 秒',
  //   completedAt: '2026-07-18 09:06',
  //   parameters: { 增强级别: '高', 超分倍数: '2x' },
  //   outputDescription: '卫星图像处理完成，分辨率提升 2 倍，地物边界更加清晰。',
  // },
]
