/**
 * 缩放和平移功能 composable
 */
import { ref, computed } from 'vue'

export function useZoomPan() {
  // 缩放和平移状态
  const zoomLevel = ref(1)
  const panOffset = ref({ x: 0, y: 0 })
  const isPanning = ref(false)
  const panStart = ref({ x: 0, y: 0 })

  // 缩放控制方法
  const zoomIn = () => {
    zoomLevel.value = Math.min(zoomLevel.value * 1.25, 5)
  }

  const zoomOut = () => {
    zoomLevel.value = Math.max(zoomLevel.value / 1.25, 0.25)
  }

  const resetZoom = () => {
    zoomLevel.value = 1
    panOffset.value = { x: 0, y: 0 }
  }

  // 鼠标滚轮缩放处理
  const handleWheel = (e, canvasContainer) => {
    const delta = e.deltaY > 0 ? 0.9 : 1.1
    const newZoom = Math.max(0.25, Math.min(5, zoomLevel.value * delta))
    
    // 以鼠标位置为中心缩放
    if (canvasContainer) {
      const rect = canvasContainer.getBoundingClientRect()
      const mouseX = e.clientX - rect.left - rect.width / 2
      const mouseY = e.clientY - rect.top - rect.height / 2
      
      const zoomRatio = newZoom / zoomLevel.value
      panOffset.value = {
        x: mouseX - (mouseX - panOffset.value.x) * zoomRatio,
        y: mouseY - (mouseY - panOffset.value.y) * zoomRatio
      }
    }
    
    zoomLevel.value = newZoom
  }

  // 开始平移
  const startPan = (e) => {
    isPanning.value = true
    panStart.value = { 
      x: e.clientX - panOffset.value.x, 
      y: e.clientY - panOffset.value.y 
    }
  }

  // 更新平移
  const updatePan = (e) => {
    if (isPanning.value) {
      panOffset.value = {
        x: e.clientX - panStart.value.x,
        y: e.clientY - panStart.value.y
      }
    }
  }

  // 结束平移
  const endPan = () => {
    isPanning.value = false
  }

  // 缩放样式计算
  const zoomableStyle = computed(() => {
    return (interactiveEnabled = false) => {
      let cursor = 'grab'
      if (isPanning.value) {
        cursor = 'grabbing'
      } else if (interactiveEnabled) {
        cursor = 'crosshair'
      }
      
      return {
        transform: `translate(${panOffset.value.x}px, ${panOffset.value.y}px) scale(${zoomLevel.value})`,
        transformOrigin: 'center center',
        cursor
      }
    }
  })

  return {
    zoomLevel,
    panOffset,
    isPanning,
    panStart,
    zoomIn,
    zoomOut,
    resetZoom,
    handleWheel,
    startPan,
    updatePan,
    endPan,
    zoomableStyle
  }
}
