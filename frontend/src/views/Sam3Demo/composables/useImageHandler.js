/**
 * 图像处理功能 composable
 */
import { ref, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'

export function useImageHandler() {
  // 图像状态
  const imageUrl = ref(null)
  const imageFile = ref(null)
  const imageSize = ref({ width: 0, height: 0 })
  const displaySize = ref({ width: 0, height: 0 })
  const scale = ref(1)
  
  // GeoTIFF 相关状态
  const geoInfo = ref(null)
  const mapBounds = ref(null)
  const isGeoTiff = ref(false)
  const currentProcessingMode = ref('auto')
  
  // 加载状态
  const isLoading = ref(false)
  const loadingText = ref('')

  // 处理图像选择
  const handleImageSelect = async (file, callbacks) => {
    if (!file.raw) return
    
    const filename = file.raw.name.toLowerCase()
    const isTiff = filename.endsWith('.tif') || filename.endsWith('.tiff')
    
    imageFile.value = file.raw
    isGeoTiff.value = isTiff
    
    // 清空之前的结果
    if (callbacks.clearAll) callbacks.clearAll()
    geoInfo.value = null
    mapBounds.value = null
    
    if (isTiff) {
      const fileSizeMB = file.raw.size / (1024 * 1024)
      
      if (fileSizeMB > 50) {
        await showProcessingModeDialog(file.raw, fileSizeMB)
      } else {
        await uploadGeoTiff(file.raw, 'auto')
      }
    } else {
      imageUrl.value = URL.createObjectURL(file.raw)
      await initializeSAM3()
    }
  }

  // 显示处理方式选择对话框
  const showProcessingModeDialog = async (file, fileSizeMB) => {
    try {
      await ElMessageBox.confirm(
        `<div style="line-height: 1.8">
          <p><strong>检测到大型 GeoTIFF 文件</strong></p>
          <p>文件大小: <span style="color: #f59e0b; font-weight: bold">${fileSizeMB.toFixed(1)} MB</span></p>
          <p style="margin-top: 10px">请选择处理方式:</p>
          <ul style="margin: 10px 0; padding-left: 20px">
            <li><strong>降采样模式</strong>: 快速加载，适合预览（精度较低）</li>
            <li><strong>分块处理模式</strong>: 分块分割后合并，高精度（较慢）</li>
          </ul>
        </div>`,
        '大型文件处理',
        {
          confirmButtonText: '降采样（快速）',
          cancelButtonText: '分块处理（精确）',
          distinguishCancelAndClose: true,
          dangerouslyUseHTMLString: true,
          type: 'warning',
          customClass: 'large-file-dialog'
        }
      )
      await uploadGeoTiff(file, 'downsample')
    } catch (action) {
      if (action === 'cancel') {
        await uploadGeoTiff(file, 'tiling')
      } else {
        ElMessage.info('已取消上传')
      }
    }
  }

  // 上传 GeoTIFF
  const uploadGeoTiff = async (file, processingMode = 'auto') => {
    isLoading.value = true
    
    const modeText = {
      'auto': '自动处理',
      'downsample': '降采样处理',
      'tiling': '分块处理'
    }
    loadingText.value = `${modeText[processingMode] || '处理'} GeoTIFF...`
    
    try {
      const formData = new FormData()
      formData.append('file', file)
      formData.append('processing_mode', processingMode)
      
      const response = await fetch('/api/sam_demo/upload_geotiff', {
        method: 'POST',
        body: formData
      })
      
      const result = await response.json()
      
      if (!result.success) {
        throw new Error(result.message)
      }
      
      imageUrl.value = `data:image/jpeg;base64,${result.preview}`
      geoInfo.value = result.geo_info
      mapBounds.value = result.map_bounds
      currentProcessingMode.value = processingMode
      
      const actualSize = result.display_size || result.original_size
      imageSize.value = {
        width: actualSize.width,
        height: actualSize.height
      }
      
      const scaleInfo = result.geo_info?.scale_factor 
        ? ` (缩放 ${(result.geo_info.scale_factor * 100).toFixed(0)}%)`
        : ''
      ElMessage.success(`GeoTIFF 加载成功${scaleInfo}，SAM 3 已就绪`)
      
      if (result.geo_info?.crs) {
        ElMessage.info(`坐标系: ${result.geo_info.crs}`)
      }
      
    } catch (error) {
      console.error('GeoTIFF 上传失败:', error)
      ElMessage.error(`GeoTIFF 处理失败: ${error.message}`)
    } finally {
      isLoading.value = false
      loadingText.value = ''
    }
  }

  // 初始化 SAM3
  const initializeSAM3 = async () => {
    isLoading.value = true
    loadingText.value = '初始化 SAM 3...'
    
    try {
      // 切换到 SAM 3 模型
      const switchResponse = await fetch('/api/sam_demo/switch_model', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ model_version: 'sam3' })
      })
      
      const switchResult = await switchResponse.json()
      if (!switchResult.success) {
        throw new Error(switchResult.message)
      }
      
      // 上传图像
      loadingText.value = '上传图像...'
      const formData = new FormData()
      formData.append('image', imageFile.value)
      
      const response = await fetch('/api/sam_demo/set_image', {
        method: 'POST',
        body: formData
      })
      
      const result = await response.json()
      if (!result.success) {
        throw new Error(result.message)
      }
      
      imageSize.value = {
        width: result.width,
        height: result.height
      }
      
      ElMessage.success('SAM 3 已就绪')
    } catch (error) {
      console.error('初始化失败', error)
      ElMessage.error(`初始化失败: ${error.message}`)
    } finally {
      isLoading.value = false
      loadingText.value = ''
    }
  }

  // 加载示例图像
  const loadSampleImage = async (sample) => {
    const response = await fetch(sample.url)
    const blob = await response.blob()
    imageFile.value = new File([blob], sample.name, { type: 'image/jpeg' })
    imageUrl.value = sample.url
    isGeoTiff.value = false
    geoInfo.value = null
    
    await initializeSAM3()
  }

  // 图像加载完成处理
  const handleImageLoad = (imageEl, canvasContainer, interactionCanvas, isGeoTiffValue) => {
    if (!imageEl || !canvasContainer) return
    
    const img = imageEl
    const dispWidth = img.clientWidth
    const dispHeight = img.clientHeight
    
    const naturalW = isGeoTiffValue && imageSize.value.width > 0 
      ? imageSize.value.width 
      : img.naturalWidth
    const naturalH = isGeoTiffValue && imageSize.value.height > 0 
      ? imageSize.value.height 
      : img.naturalHeight
    
    displaySize.value = { width: dispWidth, height: dispHeight }
    scale.value = naturalW / dispWidth
    
    console.log(`[handleImageLoad] 原始尺寸: ${naturalW}x${naturalH}, 显示尺寸: ${dispWidth}x${dispHeight}, scale: ${scale.value}`)
    
    if (interactionCanvas) {
      interactionCanvas.width = dispWidth
      interactionCanvas.height = dispHeight
      interactionCanvas.style.width = `${dispWidth}px`
      interactionCanvas.style.height = `${dispHeight}px`
    }
  }

  // 清理资源
  const cleanup = () => {
    if (imageUrl.value && imageUrl.value.startsWith('blob:')) {
      URL.revokeObjectURL(imageUrl.value)
    }
  }

  return {
    // 状态
    imageUrl,
    imageFile,
    imageSize,
    displaySize,
    scale,
    geoInfo,
    mapBounds,
    isGeoTiff,
    currentProcessingMode,
    isLoading,
    loadingText,
    
    // 方法
    handleImageSelect,
    uploadGeoTiff,
    initializeSAM3,
    loadSampleImage,
    handleImageLoad,
    cleanup
  }
}
