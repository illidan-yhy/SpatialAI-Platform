export interface MenuItem {
  path: string
  title: string
  icon: string
  group: string
  comingSoon?: boolean
  adminOnly?: boolean
}

export const menuGroups: { label: string; items: MenuItem[] }[] = [
  {
    label: '核心功能',
    items: [
      // 工作台依赖的统计接口尚未实现，暂不展示。
      // { path: '/dashboard', title: '工作台', icon: 'DataBoard', group: 'core' },
      { path: '/process', title: '空间组学分析', icon: 'PictureFilled', group: 'core' },
      { path: '/tasks', title: '任务中心', icon: 'List', group: 'core' },
      { path: '/history', title: '历史记录', icon: 'Clock', group: 'core' },
      { path: '/wallet', title: '我的钱包', icon: 'DataBoard', group: 'core' },
    ],
  },
  {
    label: '管理',
    items: [
      { path: '/users', title: '用户管理', icon: 'UserFilled', group: 'admin', adminOnly: true },
      { path: '/admin/uploads', title: '上传管理', icon: 'Monitor', group: 'admin', adminOnly: true },
      { path: '/admin/tasks', title: '任务监控', icon: 'List', group: 'admin', adminOnly: true },
      // 后端当前未开放模型运维和系统设置接口。
      // { path: '/models', title: '模型服务', icon: 'Monitor', group: 'admin' },
      // { path: '/settings', title: '系统设置', icon: 'Setting', group: 'admin' },
    ],
  },
  // {
  //   label: '扩展能力',
  //   items: [
  //     { path: '/agents', title: 'Agent 中心', icon: 'MagicStick', group: 'ext', comingSoon: true },
  //     { path: '/knowledge', title: '知识库', icon: 'Reading', group: 'ext', comingSoon: true },
  //     { path: '/workflow', title: '工作流', icon: 'Connection', group: 'ext', comingSoon: true },
  //   ],
  // },
]
