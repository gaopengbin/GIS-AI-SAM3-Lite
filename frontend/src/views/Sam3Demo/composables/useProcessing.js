/**
 * 标准化处理功能 composable
 */
import { ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { defaultProcessingConfig } from '../constants'

export function useProcessing() {
  // 处理面板状态
  const processingPanelVisible = ref(false)
  const processingPreset = ref('default')
  const isProcessing = ref(false)
  const processingProgress = ref(0)
  const processingMessage = ref('')
  const lastProcessingResult = ref(null)
  
  // 处理配置
  const processingConfig = ref(JSON.parse(JSON.stringify(defaultProcessingConfig)))

  // 打开处理面板
  const openProcessingPanel = () => {
    lastProcessingResult.value = null
    processingProgress.value = 0
    processingMessage.value = ''
    processingPanelVisible.value = true
  }

  // 重置处理配置
  const resetProcessingConfig = () => {
    processingConfig.value = JSON.parse(JSON.stringify(defaultProcessingConfig))
    processingPreset.value = 'default'
    ElMessage.info('配置已重置为默认值')
  }

  // 应用预设配置
  const applyPreset = async (preset) => {
    try {
      const response = await fetch('/api/geotiff/processing-presets')
      const data = await response.json()
      
      if (data.presets && data.presets[preset]) {
        const presetConfig = data.presets[preset]
        Object.keys(presetConfig).forEach(key => {
          if (processingConfig.value.hasOwnProperty(key)) {
            processingConfig.value[key] = presetConfig[key]
          }
        })
      }
    } catch (error) {
      console.warn('获取预设配置失败:', error)
    }
  }

  // 执行标准化处理
  const runProcessing = async (callbacks) => {
    const { segmentResult, isGeoTiff, geojsonResult, viewMode, updateMapGeoJson } = callbacks
    
    if (!segmentResult || !isGeoTiff) {
      ElMessage.warning('请先进行 GeoTIFF 分割')
      return
    }
    
    isProcessing.value = true
    processingProgress.value = 10
    processingMessage.value = '正在提交处理请求...'
    lastProcessingResult.value = null
    
    try {
      processingProgress.value = 30
      processingMessage.value = '正在处理掩膜...'
      
      const response = await fetch('/api/geotiff/regenerate-geojson', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          use_pipeline: true,
          processing_preset: processingPreset.value,
          processing_config: processingConfig.value
        })
      })
      
      processingProgress.value = 80
      processingMessage.value = '正在生成结果...'
      
      const data = await response.json()
      
      processingProgress.value = 100
      
      if (data.success) {
        geojsonResult.value = data.geojson
        
        lastProcessingResult.value = {
          success: true,
          message: `处理完成！生成 ${data.geojson?.features?.length || 0} 个要素`,
          quality_report: data.quality_report,
          processing_log: data.processing_log
        }
        
        processingMessage.value = '处理完成！'
        ElMessage.success(`标准化处理完成，${data.geojson?.features?.length || 0} 个要素`)
        
        // 无论当前是否在地图模式，都调用更新函数（由调用方决定是否更新地图）
        if (updateMapGeoJson) {
          updateMapGeoJson()
        }
      } else {
        lastProcessingResult.value = {
          success: false,
          message: data.message || '处理失败'
        }
        processingMessage.value = '处理失败'
        ElMessage.error(data.message || '处理失败')
      }
    } catch (error) {
      console.error('标准化处理失败', error)
      lastProcessingResult.value = {
        success: false,
        message: `网络错误: ${error.message}`
      }
      processingMessage.value = '处理失败'
      ElMessage.error(`处理失败: ${error.message}`)
    } finally {
      isProcessing.value = false
    }
  }

  return {
    // 状态
    processingPanelVisible,
    processingPreset,
    isProcessing,
    processingProgress,
    processingMessage,
    lastProcessingResult,
    processingConfig,
    
    // 方法
    openProcessingPanel,
    resetProcessingConfig,
    applyPreset,
    runProcessing
  }
}
