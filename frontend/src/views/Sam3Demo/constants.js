/**
 * SAM3 Demo 常量配置
 */

// 分类词库 - 大类和小类
export const categoryGroups = [
  {
    name: '遥感地物',
    icon: '🛰️',
    color: '#8b5cf6',
    items: [
      { text: '建筑物', icon: '🏢' },
      { text: '道路', icon: '🛣️' },
      { text: '水体', icon: '💧' },
      { text: '植被', icon: '🌲' },
      { text: '农田', icon: '🌾' },
      { text: '桥梁', icon: '🌉' },
      { text: '停车场', icon: '🅿️' },
      { text: '机场', icon: '✈️' },
      { text: '港口', icon: '⚓' },
    ]
  },
  {
    name: '交通工具',
    icon: '🚗',
    color: '#f59e0b',
    items: [
      { text: '汽车', icon: '🚗' },
      { text: '卡车', icon: '🚚' },
      { text: '公交车', icon: '🚌' },
      { text: '飞机', icon: '✈️' },
      { text: '船舶', icon: '🚢' },
      { text: '火车', icon: '🚂' },
      { text: '摩托车', icon: '🏍️' },
      { text: '自行车', icon: '🚲' },
    ]
  },
  {
    name: '自然景观',
    icon: '🏔️',
    color: '#10b981',
    items: [
      { text: '山脉', icon: '🏔️' },
      { text: '森林', icon: '🌳' },
      { text: '河流', icon: '🏞️' },
      { text: '湖泊', icon: '🌊' },
      { text: '草地', icon: '🌿' },
      { text: '沙漠', icon: '🏜️' },
      { text: '海滩', icon: '🏖️' },
      { text: '岛屿', icon: '🏝️' },
    ]
  },
  {
    name: '人物动物',
    icon: '👤',
    color: '#ec4899',
    items: [
      { text: 'person', icon: '👤' },
      { text: 'face', icon: '😀' },
      { text: 'hand', icon: '✋' },
      { text: 'cat', icon: '🐱' },
      { text: 'dog', icon: '🐕' },
      { text: 'bird', icon: '🐦' },
      { text: 'horse', icon: '🐴' },
      { text: 'cow', icon: '🐄' },
    ]
  },
  {
    name: '日常物品',
    icon: '📦',
    color: '#3b82f6',
    items: [
      { text: 'chair', icon: '🪑' },
      { text: 'table', icon: '🪑' },
      { text: 'bottle', icon: '🍾' },
      { text: 'cup', icon: '🥤' },
      { text: 'phone', icon: '📱' },
      { text: 'laptop', icon: '💻' },
      { text: 'book', icon: '📚' },
      { text: 'bag', icon: '👜' },
    ]
  }
]

// 快捷预设
export const quickPresets = [
  { text: '建筑物', icon: '🏢' },
  { text: '道路', icon: '🛣️' },
  { text: '车辆', icon: '🚗' },
  { text: 'person', icon: '👤' },
]

// 预设描述
export const presetDescriptions = {
  default: '默认配置，适用于一般地物提取',
  buildings: '建筑物提取优化，启用直角化，适合提取房屋、厂房等',
  roads: '道路提取优化，更多平滑迭代，适合提取道路、河流等线状地物',
  water: '水体提取优化，更大简化容差，适合提取湖泊、水库等面状水体'
}

// 预定义颜色
export const predefineColors = [
  '#8b5cf6', '#f59e0b', '#10b981', '#ec4899', '#3b82f6',
  '#ef4444', '#14b8a6', '#f97316', '#8b5cf6', '#06b6d4',
  '#84cc16', '#a855f7', '#f43f5e', '#22c55e', '#0ea5e9'
]

// 默认处理配置
export const defaultProcessingConfig = {
  // 掩膜预处理
  morphology_enabled: true,
  morphology_kernel_size: 3,
  min_area_pixels: 200,
  fill_holes: true,
  max_hole_area: 500,
  
  // 几何优化
  simplify_tolerance: 2.0,    // 简化容差（像素），正交化前需要先简化
  smooth_iterations: 2,
  smooth_factor: 0.3,
  regularize_enabled: true,   // 启用正交化（横平竖直）
  regularize_threshold: 15,
  
  // 拓扑处理
  remove_overlaps: true,
  overlap_threshold: 10,   // 重叠阈值(%)，重叠比例超过此值才消除
  fill_gaps: false,
  gap_threshold: 5,
  merge_adjacent: false,
  merge_distance: 2.0
}

// 示例图像配置
export const sampleImages = [
  // { name: '城市', thumb: '/samples/city.jpg', url: '/samples/city.jpg' },
  // { name: '卡车', thumb: '/samples/truck.jpg', url: '/samples/truck.jpg' },
]
