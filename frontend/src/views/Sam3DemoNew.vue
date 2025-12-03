<template>
  <div class="sam3-demo">
    <!-- 头部 -->
    <header class="demo-header">
      <div class="header-left">
        <h1>
          <span class="sam3-badge">SAM 3</span>
          GIS-AI SAM3 Lite - 智能分割工具
        </h1>
      </div>
      <div class="header-right">
        <el-button 
          type="primary" 
          text 
          circle 
          size="large"
          class="header-btn"
          :title="isFullscreen ? '退出全屏' : '全屏'"
          @click="toggleFullscreen"
        >
          <el-icon :size="20">
            <FullScreen v-if="!isFullscreen" />
            <Close v-else />
          </el-icon>
        </el-button>
        <el-button 
          type="primary" 
          text 
          circle 
          size="large"
          class="header-btn"
          title="帮助"
          @click="helpPanelVisible = true"
        >
          <el-icon :size="20"><QuestionFilled /></el-icon>
        </el-button>
        <el-tag :type="statusType" size="large">{{ statusText }}</el-tag>
      </div>
    </header>

    <!-- 帮助面板 -->
    <HelpPanel v-model:visible="helpPanelVisible" />

    <!-- 主体内容 -->
    <div class="demo-content">
      <!-- 左侧工具栏 -->
      <ResizablePanel 
        side="left" 
        title="工具栏"
        :default-width="320"
        :min-width="260"
        :max-width="450"
        v-model:collapsed="leftPanelCollapsed"
      >
        <ToolPanel
          :geoInfo="geoInfo"
          :sampleImages="sampleImages"
          :selectedCategories="selectedCategories"
          :textPrompt="textPrompt"
          :categoryGroups="categoryGroups"
          :quickPresets="quickPresets"
          :isSegmenting="isSegmenting"
          :currentMode="currentMode"
          :imageUrl="imageUrl"
          :progressInfo="progressInfo"
          :interactiveEnabled="interactiveEnabled"
          :interactionMode="interactionMode"
          :promptPoints="promptPoints"
          :promptBox="promptBox"
          :segmentResult="segmentResult"
          :bestScore="bestScore"
          :selectedMaskIndex="selectedMaskIndex"
          :isRegularizing="isRegularizing"
          :isRegularized="isRegularized"
          :isGeoTiff="isGeoTiff"
          :processingMode="userProcessingMode"
          @imageSelect="handleImageSelect"
          @loadSample="loadSampleImage"
          @update:selectedCategories="selectedCategories = $event"
          @update:textPrompt="textPrompt = $event"
          @runTextSegmentation="runTextSegmentation"
          @update:interactiveEnabled="interactiveEnabled = $event"
          @update:interactionMode="interactionMode = $event"
          @removePoint="removePoint"
          @clearPrompts="clearPrompts"
          @clearBox="promptBox = null"
          @runInteractiveSegmentation="runInteractiveSegmentation"
          @update:selectedMaskIndex="selectedMaskIndex = $event"
          @exportMask="exportMask"
          @regularize="runRegularization"
          @update:processingMode="userProcessingMode = $event"
        />
      </ResizablePanel>

      <!-- 中间画布区域 -->
      <CanvasArea
        ref="canvasAreaRef"
        :imageUrl="imageUrl"
        :isGeoTiff="isGeoTiff"
        :geoInfo="geoInfo"
        :geojsonResult="geojsonResult"
        :segmentResult="segmentResult"
        :displaySize="displaySize"
        :scale="scale"
        :zoomLevel="zoomLevel"
        :panOffset="panOffset"
        :isPanning="isPanning"
        :showBoxes="showBoxes"
        :showMasks="showMasks"
        :filteredBoxes="filteredBoxes"
        :filteredMasks="filteredMasks"
        :hoveredBoxIndex="hoveredBoxIndex"
        :selectedMaskIndex="selectedMaskIndex"
        :focusPosition="focusPosition"
        :showFocusCross="showFocusCross"
        :interactiveEnabled="interactiveEnabled"
        :interactionMode="interactionMode"
        :isLoading="isLoading"
        :loadingText="loadingText"
        :detectedCategories="detectedCategories"
        :viewMode="viewMode"
        :processingPanelVisible="processingPanelVisible"
        :processingPreset="processingPreset"
        :processingConfig="processingConfig"
        :presetDescriptions="presetDescriptions"
        :isProcessing="isProcessing"
        :processingProgress="processingProgress"
        :processingMessage="processingMessage"
        :lastProcessingResult="lastProcessingResult"
        :expandedCategories="expandedCategories"
        :categoryVisibility="categoryVisibility"
        :maskVisibility="maskVisibility"
        :hoveredMaskIndex="hoveredMaskIndex"
        :is3DMode="is3DMode"
        @update:viewMode="viewMode = $event"
        @update:showBoxes="showBoxes = $event"
        @update:showMasks="showMasks = $event"
        @update:hoveredBoxIndex="hoveredBoxIndex = $event"
        @update:selectedMaskIndex="selectedMaskIndex = $event"
        @update:expandedCategories="expandedCategories = $event"
        @update:hoveredMaskIndex="hoveredMaskIndex = $event"
        @update:processingPanelVisible="processingPanelVisible = $event"
        @update:processingPreset="processingPreset = $event"
        @imageLoad="handleImageLoad"
        @mouseDown="handleMouseDown"
        @mouseMove="handleMouseMove"
        @mouseUp="handleMouseUp"
        @rightClick="handleRightClick"
        @wheel="handleWheel"
        @focusOnMask="focusOnMask"
        @toggleCategoryVisibility="toggleCategoryVisibility"
        @toggleMaskVisibility="toggleMaskVisibility"
        @showAllMasks="showAllMasks"
        @hideAllMasks="hideAllMasks"
        @showAllCategories="showAllCategories"
        @hideAllCategories="hideAllCategories"
        @switchBasemap="switchBasemap"
        @toggleImageLayer="toggleImageLayer"
        :imageLayerVisible="imageLayerVisible"
        @resetProcessingConfig="resetProcessingConfig"
        @runProcessing="runProcessing"
        @zoomIn="zoomIn"
        @zoomOut="zoomOut"
        @resetZoom="resetZoom"
        @toggle3D="toggle3D"
      />

      <!-- 右侧信息面板 -->
      <ResizablePanel 
        side="right" 
        title="结果"
        :default-width="300"
        :min-width="240"
        :max-width="420"
        v-model:collapsed="rightPanelCollapsed"
      >
        <InfoPanel
          :detectedCategories="detectedCategories"
          :confidenceRange="confidenceRange"
          :categoryVisibility="categoryVisibility"
          :simplifyMode="simplifyMode"
          :simplifyTolerance="simplifyTolerance"
          :isGeoTiff="isGeoTiff"
          :geoInfo="geoInfo"
          :geojsonResult="geojsonResult"
          :segmentHistory="segmentHistory"
          @update:confidenceRange="confidenceRange = $event"
          @update:simplifyMode="simplifyMode = $event"
          @update:simplifyTolerance="simplifyTolerance = $event"
          @toggleCategoryVisibility="toggleCategoryVisibility"
          @showAllCategories="showAllCategories"
          @hideAllCategories="hideAllCategories"
          @downloadGeoJSON="downloadGeoJSON"
          @copyGeoJSON="copyGeoJSON"
          @openProcessingPanel="openProcessingPanel"
          @restoreHistory="restoreHistory"
        />
      </ResizablePanel>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import { QuestionFilled, FullScreen, Close } from '@element-plus/icons-vue'

// 导入常量
import { 
  categoryGroups, 
  quickPresets, 
  presetDescriptions,
  defaultProcessingConfig,
  sampleImages 
} from './Sam3Demo/constants'
import { generateCategoryColor, buildCategoryColorMap } from './Sam3Demo/utils'

// 导入组件
import { ToolPanel, CanvasArea, InfoPanel, HelpPanel, ResizablePanel } from './Sam3Demo/components'

// 导入 composables
import { useZoomPan } from './Sam3Demo/composables/useZoomPan'
import { useSegmentation } from './Sam3Demo/composables/useSegmentation'
import { useImageHandler } from './Sam3Demo/composables/useImageHandler'
import { useInteraction } from './Sam3Demo/composables/useInteraction'
import { useProcessing } from './Sam3Demo/composables/useProcessing'
import { useMap } from './Sam3Demo/composables/useMap'

// ==================== Composables ====================
const {
  zoomLevel, panOffset, isPanning, zoomIn, zoomOut, resetZoom,
  handleWheel: onWheel, startPan, updatePan, endPan
} = useZoomPan()

const {
  isSegmenting, currentMode, segmentResult, selectedMaskIndex, segmentHistory,
  showBoxes, showMasks, hoveredBoxIndex, hoveredMaskIndex, confidenceRange,
  categoryVisibility, maskVisibility, categoryColors, focusPosition, showFocusCross,
  geojsonResult, progressInfo, bestScore, pollTaskStatus, startProgressMonitor,
  stopProgressMonitor, toggleMaskVisibility, showAllMasks, hideAllMasks,
  toggleCategoryVisibility, showAllCategories: showAllCategoriesBase,
  hideAllCategories: hideAllCategoriesBase, focusOnMask: focusOnMaskBase,
  addToHistory, restoreHistory: restoreHistoryBase, clearResults, exportMask,
  downloadGeoJSON, copyGeoJSON
} = useSegmentation()

const {
  imageUrl, imageFile, imageSize, displaySize, scale, geoInfo, isGeoTiff,
  currentProcessingMode, isLoading, loadingText,
  handleImageSelect: handleImageSelectBase, loadSampleImage: loadSampleImageBase,
  handleImageLoad: handleImageLoadBase, cleanup
} = useImageHandler()

const {
  interactiveEnabled, interactionMode, promptPoints, promptBox, isDrawingBox,
  getCanvasCoords, drawInteractionLayer, addForegroundPoint, addBackgroundPoint,
  removePoint, startDrawBox, updateDrawBox, finishDrawBox, clearPrompts
} = useInteraction()

const {
  processingPanelVisible, processingPreset, isProcessing, processingProgress,
  processingMessage, lastProcessingResult, processingConfig,
  openProcessingPanel, resetProcessingConfig, applyPreset, runProcessing: runProcessingBase
} = useProcessing()

const { viewMode, mapInitialized, is3DMode, imageLayerVisible, isMapInitialized, initMap, updateMapGeoJson, destroyMap, toggle3D, setMapStyle, toggleImageLayer } = useMap()

// ==================== 额外状态 ====================
const textPrompt = ref('')
const selectedCategories = ref([])
const expandedCategories = ref([])
const simplifyMode = ref('auto')
const simplifyTolerance = ref(1.0)
const canvasAreaRef = ref(null)
const helpPanelVisible = ref(false)
const leftPanelCollapsed = ref(false)
const rightPanelCollapsed = ref(true)
const isFullscreen = ref(false)

// 处理模式选择 (用户手动选择，优先于自动推荐)
const userProcessingMode = ref('auto')  // 'auto' | 'normal' | 'tiling'

// 规整化相关状态
const isRegularizing = ref(false)
const isRegularized = ref(false)

// ==================== 计算属性 ====================
const statusType = computed(() => {
  if (isLoading.value || isSegmenting.value) return 'warning'
  if (imageUrl.value) return 'success'
  return 'info'
})

const statusText = computed(() => {
  if (isLoading.value) return loadingText.value
  if (isSegmenting.value) return '分割中...'
  if (imageUrl.value) return 'SAM 3 就绪'
  return '等待上传'
})

const categoryColorMap = computed(() => buildCategoryColorMap())

const getCategoryColor = (label) => {
  if (categoryColors.value[label]) return categoryColors.value[label]
  return categoryColorMap.value[label] || generateCategoryColor(Object.keys(categoryColorMap.value).length)
}

const displayBoxes = computed(() => {
  if (!segmentResult.value?.boxes || !imageUrl.value) return []
  const labels = segmentResult.value.labels || []
  return segmentResult.value.boxes.map((box, idx) => ({
    coords: Array.isArray(box) ? box : [box.x1 || 0, box.y1 || 0, box.x2 || 0, box.y2 || 0],
    label: labels[idx] || segmentResult.value.text || 'object',
    score: segmentResult.value.masks?.[idx]?.score || 0,
    maskIndex: idx
  }))
})

const filteredBoxes = computed(() => {
  const minConf = confidenceRange.value[0] / 100
  const maxConf = confidenceRange.value[1] / 100
  return displayBoxes.value.filter(box => {
    if (box.score < minConf || box.score > maxConf) return false
    if (categoryVisibility.value[box.label] === false) return false
    return true
  })
})

const filteredMasks = computed(() => {
  if (!segmentResult.value) return []
  
  // 如果有合并掩膜（分块处理模式），直接返回单个合并掩膜
  if (segmentResult.value.combined_mask) {
    return [{
      url: `data:image/png;base64,${segmentResult.value.combined_mask}`,
      score: 1,
      label: segmentResult.value.text || 'object',
      maskIndex: 0,
      color: getCategoryColor(segmentResult.value.text || 'object')
    }]
  }
  
  // 普通模式：每个目标有独立的掩膜
  if (!segmentResult.value.masks) return []
  const minConf = confidenceRange.value[0] / 100
  const maxConf = confidenceRange.value[1] / 100
  const labels = segmentResult.value.labels || []
  return segmentResult.value.masks
    .map((mask, idx) => {
      const label = labels[idx] || segmentResult.value.text || 'object'
      // 兼容两种格式：mask.mask (base64) 或直接没有 mask 字段
      const maskData = mask.mask
      if (!maskData) return null  // 没有掩膜数据的跳过
      return { url: `data:image/png;base64,${maskData}`, score: mask.score || 0, label, maskIndex: idx, color: getCategoryColor(label) }
    })
    .filter(mask => {
      if (!mask) return false  // 过滤掉 null
      if (mask.score < minConf || mask.score > maxConf) return false
      if (categoryVisibility.value[mask.label] === false) return false
      if (maskVisibility.value[mask.maskIndex] === false) return false
      return true
    })
})

const detectedCategories = computed(() => {
  if (!displayBoxes.value.length) return []
  const categoryMap = {}
  displayBoxes.value.forEach(box => {
    if (!categoryMap[box.label]) {
      categoryMap[box.label] = { label: box.label, count: 0, scores: [], color: getCategoryColor(box.label), visible: categoryVisibility.value[box.label] !== false }
    }
    categoryMap[box.label].count++
    categoryMap[box.label].scores.push(box.score)
  })
  return Object.values(categoryMap).map(cat => ({
    ...cat,
    avgScore: cat.scores.reduce((a, b) => a + b, 0) / cat.scores.length,
    minScore: Math.min(...cat.scores),
    maxScore: Math.max(...cat.scores)
  }))
})

// ==================== 方法 ====================
const handleImageSelect = async (file) => {
  // 上传新图片时销毁旧地图，以便下次切换到地图模式时重新初始化
  destroyMap()
  await handleImageSelectBase(file, { clearAll: () => { clearPrompts(); clearResults() } })
}

const loadSampleImage = async (sample) => {
  // 加载示例图片时也销毁旧地图
  destroyMap()
  clearPrompts(); clearResults()
  await loadSampleImageBase(sample)
}

const handleImageLoad = () => {
  if (canvasAreaRef.value) {
    const refs = canvasAreaRef.value.getRefs()
    handleImageLoadBase(refs.imageEl, refs.canvasContainer, refs.interactionCanvas, isGeoTiff.value)
    drawInteractionLayer(refs.interactionCanvas, scale.value)
    // 确保 ResizeObserver 已设置
    setupResizeObserver()
  }
}

const handleMouseDown = (e) => {
  if (!imageUrl.value) return
  if (e.button === 1 || (e.button === 0 && e.altKey) || (!interactiveEnabled.value && e.button === 0)) {
    startPan(e); e.preventDefault(); return
  }
  if (!interactiveEnabled.value) return
  const refs = canvasAreaRef.value?.getRefs()
  const coords = getCanvasCoords(e, refs?.imageEl, scale.value, imageSize.value, zoomLevel.value)
  if (!coords) return
  if (interactionMode.value === 'box' && e.button === 0) startDrawBox(coords)
}

const handleMouseMove = (e) => {
  if (isPanning.value) { updatePan(e); return }
  if (!isDrawingBox.value) return
  const refs = canvasAreaRef.value?.getRefs()
  const coords = getCanvasCoords(e, refs?.imageEl, scale.value, imageSize.value, zoomLevel.value)
  if (!coords) return
  updateDrawBox(coords)
  drawInteractionLayer(refs?.interactionCanvas, scale.value)
}

const handleMouseUp = (e) => {
  if (isPanning.value) { endPan(); return }
  if (!imageUrl.value || !interactiveEnabled.value) return
  const refs = canvasAreaRef.value?.getRefs()
  const coords = getCanvasCoords(e, refs?.imageEl, scale.value, imageSize.value, zoomLevel.value)
  if (!coords) return
  if (interactionMode.value === 'box' && isDrawingBox.value) finishDrawBox(coords)
  else if (interactionMode.value === 'point' && e.button === 0) addForegroundPoint(coords)
  drawInteractionLayer(refs?.interactionCanvas, scale.value)
}

const handleRightClick = (e) => {
  if (!imageUrl.value || !interactiveEnabled.value || interactionMode.value !== 'point') return
  const refs = canvasAreaRef.value?.getRefs()
  const coords = getCanvasCoords(e, refs?.imageEl, scale.value, imageSize.value, zoomLevel.value)
  if (!coords) return
  addBackgroundPoint(coords)
  drawInteractionLayer(refs?.interactionCanvas, scale.value)
}

const handleWheel = (e) => {
  if (!imageUrl.value) return
  const refs = canvasAreaRef.value?.getRefs()
  onWheel(e, refs?.canvasContainer)
}

const focusOnMask = (maskIndex) => focusOnMaskBase(maskIndex, displayBoxes.value, scale.value)
const showAllCategories = () => showAllCategoriesBase(detectedCategories.value)
const hideAllCategories = () => hideAllCategoriesBase(detectedCategories.value)
const restoreHistory = (item) => { textPrompt.value = restoreHistoryBase(item) }

// 切换底图
const switchBasemap = (basemapId) => {
  // 映射 CanvasArea 中的 basemap id 到 useMap 的 style
  const styleMap = {
    'streets': 'streets',
    'satellite': 'satellite-streets',
    'dark': 'dark'
  }
  setMapStyle(styleMap[basemapId] || 'satellite-streets')
}

const runProcessing = async () => {
  await runProcessingBase({
    segmentResult: segmentResult.value, 
    isGeoTiff: isGeoTiff.value, 
    geojsonResult, 
    viewMode: viewMode.value,
    updateMapGeoJson: () => {
      // 处理完成后，如果在地图模式则更新地图
      if (viewMode.value === 'map') {
        nextTick(() => {
          updateMapGeoJson(geojsonResult.value, getCategoryColor, confidenceRange.value, categoryVisibility.value)
        })
      }
    }
  })
}

const runTextSegmentation = async () => {
  let allCategories = [...selectedCategories.value]
  if (textPrompt.value.trim()) {
    const customItems = textPrompt.value.split(/[,，、；]/).map(s => s.trim()).filter(Boolean)
    allCategories = [...allCategories, ...customItems]
  }
  if (allCategories.length === 0 || !imageUrl.value) return
  
  const promptText = allCategories.join(', ')
  isSegmenting.value = true; currentMode.value = 'text'; segmentResult.value = null; geojsonResult.value = null
  
  try {
    let apiEndpoint = '/api/sam_demo/segment_text'
    let requestBody = { text: promptText, box_threshold: 0.25, text_threshold: 0.25 }
    let useTilingMode = false
    
    if (isGeoTiff.value) {
      // 确定实际使用的处理模式：用户选择优先，auto则使用系统推荐
      const effectiveMode = userProcessingMode.value === 'auto' ? currentProcessingMode.value : userProcessingMode.value
      
      if (effectiveMode === 'tiling') {
        useTilingMode = true; apiEndpoint = '/api/sam_demo/segment_geotiff_tiling'
        requestBody = { text: promptText, box_threshold: 0.25, text_threshold: 0.25, tile_size: geoInfo.value?.resolution?.recommended_tile_size || 1024, tile_overlap: geoInfo.value?.resolution?.recommended_tile_overlap || 128 }
        ElMessage.info('正在进行高精度分块处理，请稍候...'); startProgressMonitor()
      } else { apiEndpoint = '/api/sam_demo/segment_geotiff'; requestBody.output_geojson = true }
    }
    
    const response = await fetch(apiEndpoint, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(requestBody) })
    let result = await response.json()
    if (useTilingMode && result.task_id) result = await pollTaskStatus(result.task_id)
    stopProgressMonitor(result.success, result)
    if (!result.success) throw new Error(result.message)
    
    segmentResult.value = result; selectedMaskIndex.value = 0
    if (result.geojson) { geojsonResult.value = result.geojson; if (viewMode.value === 'map') updateMapGeoJson(geojsonResult.value, getCategoryColor, confidenceRange.value, categoryVisibility.value) }
    addToHistory(promptText, imageUrl.value)
    
    const categories = result.categories || allCategories
    let successMsg = `检测到 ${result.count} 个目标 [${categories.join(', ')}]`
    if (result.has_geo_coords && result.geojson_file) successMsg += ' (已生成 GeoJSON)'
    if (result.processing_mode === 'tiling') successMsg += ' [高精度模式]'
    ElMessage.success({ message: successMsg, duration: 3000 })
  } catch (error) {
    console.error('文本分割失败:', error); ElMessage.error(`分割失败: ${error.message}`); stopProgressMonitor(false)
  } finally { isSegmenting.value = false; currentMode.value = '' }
}

const runInteractiveSegmentation = async () => {
  if (promptPoints.value.length === 0 && !promptBox.value) return
  isSegmenting.value = true; currentMode.value = 'interactive'; segmentResult.value = null
  
  try {
    const payload = { multimask: true }
    if (promptPoints.value.length > 0) { payload.points = promptPoints.value.map(p => [p.x, p.y]); payload.labels = promptPoints.value.map(p => p.label) }
    if (promptBox.value) { payload.box = [promptBox.value.x1, promptBox.value.y1, promptBox.value.x2, promptBox.value.y2] }
    
    const response = await fetch('/api/sam_demo/segment', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) })
    const result = await response.json()
    if (!result.success) throw new Error(result.message)
    
    segmentResult.value = result; selectedMaskIndex.value = 0
    ElMessage.success({ message: `分割完成，置信度: ${(result.best_score * 100).toFixed(1)}%`, duration: 3000 })
  } catch (error) { console.error('交互式分割失败', error); ElMessage.error(`分割失败: ${error.message}`) }
  finally { isSegmenting.value = false; currentMode.value = '' }
}

// 建筑物规整化
const runRegularization = async () => {
  if (!segmentResult.value) {
    ElMessage.warning('请先进行分割')
    return
  }
  
  isRegularizing.value = true
  isRegularized.value = false
  
  try {
    ElMessage.info('正在进行建筑物规整化处理...')
    
    const response = await fetch('/api/regularization/process', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        use_last_result: true,
        batch_size: 32,
        min_size: 10,
        output_masks: false
      })
    })
    
    const result = await response.json()
    
    if (!result.success) {
      throw new Error(result.message)
    }
    
    // 更新分割结果
    if (result.combined_mask) {
      // 更新掩膜显示
      segmentResult.value = {
        ...segmentResult.value,
        combined_mask: result.combined_mask,
        count: result.count
      }
    }
    
    // 更新 GeoJSON
    if (result.geojson) {
      geojsonResult.value = result.geojson
      
      // 如果在地图模式下，更新地图
      if (viewMode.value === 'map' && isMapInitialized()) {
        nextTick(() => {
          updateMapGeoJson(geojsonResult.value, getCategoryColor, confidenceRange.value, categoryVisibility.value)
        })
      }
    }
    
    isRegularized.value = true
    ElMessage.success({
      message: `规整化完成，处理了 ${result.count} 个建筑物`,
      duration: 3000
    })
    
  } catch (error) {
    console.error('规整化处理失败:', error)
    ElMessage.error(`规整化失败: ${error.message}`)
  } finally {
    isRegularizing.value = false
  }
}

const handleResize = () => { if (imageUrl.value) handleImageLoad() }

// ResizeObserver 监听画布容器尺寸变化（面板展开/收起时触发）
let resizeObserver = null
const setupResizeObserver = () => {
  if (resizeObserver) return
  const refs = canvasAreaRef.value?.getRefs()
  if (refs?.canvasContainer) {
    resizeObserver = new ResizeObserver(() => {
      if (imageUrl.value) handleImageLoad()
    })
    resizeObserver.observe(refs.canvasContainer)
  }
}
const cleanupResizeObserver = () => {
  if (resizeObserver) {
    resizeObserver.disconnect()
    resizeObserver = null
  }
}

// 全屏功能
const toggleFullscreen = async () => {
  try {
    if (!document.fullscreenElement) {
      await document.documentElement.requestFullscreen()
    } else {
      await document.exitFullscreen()
    }
  } catch (err) {
    console.error('全屏切换失败:', err)
  }
}

const handleFullscreenChange = () => {
  isFullscreen.value = !!document.fullscreenElement
}

watch(viewMode, async (newMode) => {
  if (newMode === 'map' && isGeoTiff.value) {
    await nextTick()
    // 等待浏览器完成布局重排，确保地图容器有正确的尺寸
    // v-show 从 none 切换到可见后，需要额外等待一帧让浏览器完成布局
    await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))
    
    const refs = canvasAreaRef.value?.getRefs()
    
    if (isMapInitialized()) {
      // 地图已初始化，只需要刷新大小并更新 GeoJSON
      console.log('地图已初始化，刷新并更新数据')
      if (geojsonResult.value) {
        updateMapGeoJson(geojsonResult.value, getCategoryColor, confidenceRange.value, categoryVisibility.value)
      }
    } else {
      // 首次初始化地图，传入完整参数
      initMap(refs?.leafletMap, geoInfo.value, imageUrl.value, geojsonResult.value, getCategoryColor, confidenceRange.value, categoryVisibility.value)
    }
  }
})

watch([confidenceRange, categoryVisibility], () => {
  if (viewMode.value === 'map' && isMapInitialized()) {
    updateMapGeoJson(geojsonResult.value, getCategoryColor, confidenceRange.value, categoryVisibility.value)
  }
}, { deep: true })

// 监听 GeoJSON 结果变化，自动更新地图
watch(geojsonResult, (newResult) => {
  if (viewMode.value === 'map' && newResult && isMapInitialized()) {
    nextTick(() => {
      updateMapGeoJson(newResult, getCategoryColor, confidenceRange.value, categoryVisibility.value)
    })
  }
}, { deep: true })

// 监听简化参数变化，重新生成 GeoJSON
let simplifyDebounceTimer = null
watch([simplifyMode, simplifyTolerance], async () => {
  if (!isGeoTiff.value || !segmentResult.value) return
  
  // 防抖处理
  if (simplifyDebounceTimer) clearTimeout(simplifyDebounceTimer)
  simplifyDebounceTimer = setTimeout(async () => {
    await regenerateGeoJsonWithSimplify()
  }, 500)
}, { deep: true })

// 根据简化参数重新生成 GeoJSON
const regenerateGeoJsonWithSimplify = async () => {
  if (!isGeoTiff.value || !segmentResult.value) return
  
  // 计算简化容差
  let tolerance = null
  if (simplifyMode.value === 'none') {
    tolerance = 0  // 不简化
  } else if (simplifyMode.value === 'custom') {
    tolerance = simplifyTolerance.value  // 使用自定义值
  } else {
    // auto 模式，使用一个合理的默认值（1米）
    tolerance = 1.0
  }
  
  try {
    const response = await fetch('/api/geotiff/regenerate-geojson', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        use_pipeline: false,
        simplify_tolerance: tolerance
      })
    })
    
    const data = await response.json()
    
    if (data.success) {
      geojsonResult.value = data.geojson
      ElMessage.success({ message: `已更新 ${data.geojson?.features?.length || 0} 个要素`, duration: 2000 })
      
      // 地图会通过 watch(geojsonResult) 自动更新
    }
  } catch (error) {
    console.error('重新生成 GeoJSON 失败:', error)
  }
}

watch(processingPreset, (newPreset) => applyPreset(newPreset))

onMounted(() => {
  window.addEventListener('resize', handleResize)
  document.addEventListener('fullscreenchange', handleFullscreenChange)
  // 延迟设置 ResizeObserver，等待 DOM 渲染完成
  nextTick(() => setupResizeObserver())
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  document.removeEventListener('fullscreenchange', handleFullscreenChange)
  cleanupResizeObserver()
  cleanup()
  destroyMap()
})
</script>

<style scoped>
.sam3-demo {
  display: flex;
  flex-direction: column;
  height: 100vh;
  width: 100%;
  overflow: hidden;
  background: linear-gradient(135deg, #0f0f23 0%, #1a1a2e 100%);
  color: #e2e8f0;
}

.demo-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 24px;
  background: rgba(30, 41, 59, 0.8);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid rgba(139, 92, 246, 0.3);
}

.header-left { display: flex; align-items: center; gap: 16px; }

.header-right {
  display: flex;
  align-items: center;
  gap: 8px;
}

.header-btn {
  color: #a78bfa;
  transition: all 0.2s ease;
}

.header-btn:hover {
  color: #c4b5fd;
  background: rgba(139, 92, 246, 0.15);
}

.demo-header h1 {
  font-size: 20px;
  font-weight: 600;
  margin: 0;
  display: flex;
  align-items: center;
  gap: 10px;
}

.sam3-badge {
  background: linear-gradient(135deg, #8b5cf6, #a855f7);
  padding: 4px 12px;
  border-radius: 6px;
  font-size: 14px;
  font-weight: 700;
}

.demo-content { 
  display: flex; 
  flex: 1; 
  overflow: hidden;
  width: 100%;
}
</style>
