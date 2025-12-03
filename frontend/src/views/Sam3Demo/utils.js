/**
 * SAM3 Demo 工具函数
 */

import { categoryGroups } from './constants'

/**
 * 为类别生成独特颜色（基于索引，使用黄金角度分布）
 */
export const generateCategoryColor = (index) => {
  const goldenAngle = 137.508
  const hue = (index * goldenAngle) % 360
  const saturation = 65 + (index % 3) * 10  // 65-85%
  const lightness = 45 + (index % 2) * 10   // 45-55%
  return `hsl(${hue}, ${saturation}%, ${lightness}%)`
}

/**
 * 生成独立颜色（每个目标不同颜色）
 */
export const generateDistinctColor = (index) => {
  const goldenAngle = 137.508
  const hue = (index * goldenAngle) % 360
  const saturation = 70 + (index % 3) * 10  // 70-90%
  const lightness = 50 + (index % 2) * 10   // 50-60%
  return `hsl(${hue}, ${saturation}%, ${lightness}%)`
}

/**
 * 构建类别颜色映射表
 */
export const buildCategoryColorMap = () => {
  const map = {}
  let colorIndex = 0
  categoryGroups.forEach(group => {
    group.items.forEach(item => {
      map[item.text] = generateCategoryColor(colorIndex)
      colorIndex++
    })
  })
  return map
}

/**
 * 获取标签文本宽度（用于SVG标签背景）
 */
export const getBoxLabelWidth = (box) => {
  const label = `${box.label} ${(box.score * 100).toFixed(0)}%`
  // 估算宽度：中文字符约12px，英文/数字约7px
  let width = 12 // padding
  for (const char of label) {
    width += /[\u4e00-\u9fa5]/.test(char) ? 12 : 7
  }
  return Math.max(width, 50)
}

/**
 * 格式化文件大小
 */
export const formatFileSize = (bytes) => {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}
