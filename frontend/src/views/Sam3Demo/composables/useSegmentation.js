/**
 * 分割功能 composable
 */
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'

export function useSegmentation() {
  // 分割相关状态
  const isSegmenting = ref(false)
  const currentMode = ref('')
  const segmentResult = ref(null)
  const selectedMaskIndex = ref(0)
  const segmentHistory = ref([])
  
  // 显示控制
  const showBoxes = ref(true)
  const showMasks = ref(true)
  const hoveredBoxIndex = ref(-1)
  const hoveredMaskIndex = ref(-1)
  
  // 置信率过滤
  const confidenceRange = ref([0, 100])
  
  // 类别可见性控制
  const categoryVisibility = ref({})
  const maskVisibility = ref({})
  const maskColors = ref({})
  const categoryColors = ref({})
  
  // 十字聚焦效果
  const focusPosition = ref(null)
  const showFocusCross = ref(false)
  
  // GeoJSON 结果
  const geojsonResult = ref(null)
  
  // 进度信息
  const progressInfo = ref({
    stage: '',
    stage_progress: 0,
    overall_progress: 0,
    message: '',
    total_tiles: 0,
    current_tile: 0,
    total_targets: 0,
    current_target: 0,
    is_running: false,
    is_complete: false,
    error: null
  })

  // 最佳得分
  const bestScore = computed(() => {
    if (!segmentResult.value) return 0
    const score = segmentResult.value.best_score || 
                  segmentResult.value.masks?.[selectedMaskIndex.value]?.score || 0
    return (score * 100).toFixed(1)
  })

  // 当前掩膜 URL
  const currentMaskUrl = computed(() => {
    if (!segmentResult.value) return null
    
    if (segmentResult.value.combined_mask) {
      return `data:image/png;base64,${segmentResult.value.combined_mask}`
    }
    
    const mask = segmentResult.value.masks?.[selectedMaskIndex.value]
    return mask ? `data:image/png;base64,${mask.mask}` : null
  })

  // 轮询任务状态
  const pollTaskStatus = (taskId) => {
    return new Promise((resolve, reject) => {
      const poll = async () => {
        try {
          const response = await fetch(`/api/task/${taskId}`)
          const data = await response.json()
          
          if (!data.success) {
            reject(new Error(data.message || '获取任务状态失败'))
            return
          }
          
          progressInfo.value.overall_progress = data.progress || 0
          progressInfo.value.stage = data.stage || ''
          progressInfo.value.message = data.message || ''
          
          if (data.status === 'completed') {
            if (data.result) {
              resolve(data.result)
            } else {
              reject(new Error('任务完成但没有结果'))
            }
          } else if (data.status === 'failed') {
            reject(new Error(data.error || data.message || '任务失败'))
          } else {
            setTimeout(poll, 500)
          }
        } catch (error) {
          console.error('轮询任务状态失败', error)
          reject(error)
        }
      }
      poll()
    })
  }

  // 开始进度监控
  const startProgressMonitor = () => {
    progressInfo.value = {
      stage: '提交任务',
      stage_progress: 0,
      overall_progress: 0,
      message: '正在提交处理任务...',
      total_tiles: 0,
      current_tile: 0,
      total_targets: 0,
      current_target: 0,
      is_running: true,
      is_complete: false,
      error: null
    }
  }

  // 停止进度监控
  const stopProgressMonitor = (success = true, result = null) => {
    if (success && result) {
      progressInfo.value.overall_progress = 100
      progressInfo.value.stage = '完成'
      progressInfo.value.message = `检测到 ${result.count || 0} 个目标`
      progressInfo.value.is_complete = true
      progressInfo.value.is_running = false
      
      setTimeout(() => {
        progressInfo.value.stage = ''
      }, 3000)
    } else {
      progressInfo.value.error = true
      progressInfo.value.is_running = false
      progressInfo.value.stage = '处理失败'
      progressInfo.value.message = '分割处理出错'
      
      setTimeout(() => {
        progressInfo.value.stage = ''
        progressInfo.value.error = null
      }, 5000)
    }
  }

  // 切换单个掩膜可见性
  const toggleMaskVisibility = (maskIndex) => {
    maskVisibility.value = {
      ...maskVisibility.value,
      [maskIndex]: maskVisibility.value[maskIndex] === false ? true : false
    }
  }

  // 显示所有掩膜
  const showAllMasks = () => {
    const newVisibility = {}
    segmentResult.value?.masks?.forEach((_, idx) => {
      newVisibility[idx] = true
    })
    maskVisibility.value = newVisibility
  }

  // 隐藏所有掩膜
  const hideAllMasks = () => {
    const newVisibility = {}
    segmentResult.value?.masks?.forEach((_, idx) => {
      newVisibility[idx] = false
    })
    maskVisibility.value = newVisibility
  }

  // 切换类别可见性
  const toggleCategoryVisibility = (label) => {
    categoryVisibility.value = {
      ...categoryVisibility.value,
      [label]: categoryVisibility.value[label] === false ? true : false
    }
  }

  // 显示所有类别
  const showAllCategories = (detectedCategories) => {
    const newVisibility = {}
    detectedCategories.forEach(cat => {
      newVisibility[cat.label] = true
    })
    categoryVisibility.value = newVisibility
  }

  // 隐藏所有类别
  const hideAllCategories = (detectedCategories) => {
    const newVisibility = {}
    detectedCategories.forEach(cat => {
      newVisibility[cat.label] = false
    })
    categoryVisibility.value = newVisibility
  }

  // 聚焦到掩膜
  const focusOnMask = (maskIndex, displayBoxes, scale) => {
    selectedMaskIndex.value = maskIndex
    
    const box = displayBoxes.find(b => b.maskIndex === maskIndex)
    if (box && box.coords) {
      const centerX = (box.coords[0] + box.coords[2]) / 2 / scale
      const centerY = (box.coords[1] + box.coords[3]) / 2 / scale
      
      focusPosition.value = { x: centerX, y: centerY }
      showFocusCross.value = true
      
      setTimeout(() => {
        showFocusCross.value = false
      }, 2000)
    }
    
    ElMessage.info(`已聚焦目标 #${maskIndex + 1}`)
  }

  // 添加到历史
  const addToHistory = (prompt, imageUrl) => {
    if (imageUrl) {
      segmentHistory.value.unshift({
        prompt,
        thumbnail: imageUrl,
        time: new Date().toLocaleTimeString(),
        result: segmentResult.value
      })
      
      if (segmentHistory.value.length > 5) {
        segmentHistory.value.pop()
      }
    }
  }

  // 恢复历史
  const restoreHistory = (item) => {
    if (item.result) {
      segmentResult.value = item.result
      selectedMaskIndex.value = 0
    }
    return item.prompt
  }

  // 清空结果
  const clearResults = () => {
    segmentResult.value = null
    selectedMaskIndex.value = 0
    geojsonResult.value = null
  }

  // 导出掩膜
  const exportMask = () => {
    if (!currentMaskUrl.value) return
    
    const link = document.createElement('a')
    link.href = currentMaskUrl.value
    link.download = `sam3_mask_${Date.now()}.png`
    link.click()
    
    ElMessage.success('掩膜已导出')
  }

  // 下载 GeoJSON
  const downloadGeoJSON = () => {
    if (!geojsonResult.value) return
    
    const dataStr = JSON.stringify(geojsonResult.value, null, 2)
    const blob = new Blob([dataStr], { type: 'application/geo+json' })
    const url = URL.createObjectURL(blob)
    
    const link = document.createElement('a')
    link.href = url
    link.download = `segment_result_${Date.now()}.geojson`
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    URL.revokeObjectURL(url)
    
    ElMessage.success('GeoJSON 已下载')
  }

  // 复制 GeoJSON
  const copyGeoJSON = async () => {
    if (!geojsonResult.value) return
    
    try {
      const dataStr = JSON.stringify(geojsonResult.value, null, 2)
      await navigator.clipboard.writeText(dataStr)
      ElMessage.success('GeoJSON 已复制到剪贴板')
    } catch (error) {
      ElMessage.error('复制失败')
    }
  }

  return {
    // 状态
    isSegmenting,
    currentMode,
    segmentResult,
    selectedMaskIndex,
    segmentHistory,
    showBoxes,
    showMasks,
    hoveredBoxIndex,
    hoveredMaskIndex,
    confidenceRange,
    categoryVisibility,
    maskVisibility,
    maskColors,
    categoryColors,
    focusPosition,
    showFocusCross,
    geojsonResult,
    progressInfo,
    
    // 计算属性
    bestScore,
    currentMaskUrl,
    
    // 方法
    pollTaskStatus,
    startProgressMonitor,
    stopProgressMonitor,
    toggleMaskVisibility,
    showAllMasks,
    hideAllMasks,
    toggleCategoryVisibility,
    showAllCategories,
    hideAllCategories,
    focusOnMask,
    addToHistory,
    restoreHistory,
    clearResults,
    exportMask,
    downloadGeoJSON,
    copyGeoJSON
  }
}
