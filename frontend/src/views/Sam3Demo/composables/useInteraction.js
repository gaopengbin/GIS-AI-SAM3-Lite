/**
 * 交互式分割功能 composable
 */
import { ref } from 'vue'

export function useInteraction() {
  // 交互式分割状态
  const interactiveEnabled = ref(false)
  const interactionMode = ref('point')
  const promptPoints = ref([])
  const promptBox = ref(null)
  
  // 绘制框选状态
  const isDrawingBox = ref(false)
  const boxStart = ref({ x: 0, y: 0 })
  const boxEnd = ref({ x: 0, y: 0 })

  // 获取画布坐标
  const getCanvasCoords = (e, imageEl, scale, imageSize, zoomLevel) => {
    if (!imageEl) return null
    
    const imgRect = imageEl.getBoundingClientRect()
    const mouseRelX = e.clientX - imgRect.left
    const mouseRelY = e.clientY - imgRect.top
    
    const x = mouseRelX / zoomLevel
    const y = mouseRelY / zoomLevel
    
    const imgX = Math.round(x * scale)
    const imgY = Math.round(y * scale)
    
    if (imgX < 0 || imgY < 0 || imgX > imageSize.width || imgY > imageSize.height) {
      return null
    }
    
    return { x: imgX, y: imgY, displayX: x, displayY: y }
  }

  // 绘制交互层
  const drawInteractionLayer = (canvas, scale) => {
    if (!canvas) return
    
    const ctx = canvas.getContext('2d')
    ctx.clearRect(0, 0, canvas.width, canvas.height)
    
    // 绘制点
    promptPoints.value.forEach(point => {
      const x = point.x / scale
      const y = point.y / scale
      
      ctx.beginPath()
      ctx.arc(x, y, 10, 0, Math.PI * 2)
      ctx.fillStyle = point.label === 1 ? 'rgba(34, 197, 94, 0.9)' : 'rgba(239, 68, 68, 0.9)'
      ctx.fill()
      ctx.strokeStyle = 'white'
      ctx.lineWidth = 2
      ctx.stroke()
      
      ctx.fillStyle = 'white'
      ctx.font = 'bold 14px sans-serif'
      ctx.textAlign = 'center'
      ctx.textBaseline = 'middle'
      ctx.fillText(point.label === 1 ? '+' : '-', x, y)
    })
    
    // 绘制已确认的框
    if (promptBox.value) {
      const { x1, y1, x2, y2 } = promptBox.value
      const dx1 = x1 / scale
      const dy1 = y1 / scale
      const dx2 = x2 / scale
      const dy2 = y2 / scale
      
      ctx.strokeStyle = '#8b5cf6'
      ctx.lineWidth = 3
      ctx.setLineDash([8, 4])
      ctx.strokeRect(dx1, dy1, dx2 - dx1, dy2 - dy1)
      ctx.setLineDash([])
      
      // 角标
      const cornerSize = 8
      ctx.fillStyle = '#8b5cf6'
      ctx.fillRect(dx1 - 2, dy1 - 2, cornerSize, cornerSize)
      ctx.fillRect(dx2 - cornerSize + 2, dy1 - 2, cornerSize, cornerSize)
      ctx.fillRect(dx1 - 2, dy2 - cornerSize + 2, cornerSize, cornerSize)
      ctx.fillRect(dx2 - cornerSize + 2, dy2 - cornerSize + 2, cornerSize, cornerSize)
    }
    
    // 绘制正在绘制的框
    if (isDrawingBox.value) {
      const dx1 = boxStart.value.displayX
      const dy1 = boxStart.value.displayY
      const dx2 = boxEnd.value.displayX
      const dy2 = boxEnd.value.displayY
      
      ctx.strokeStyle = '#8b5cf6'
      ctx.lineWidth = 2
      ctx.setLineDash([5, 5])
      ctx.strokeRect(dx1, dy1, dx2 - dx1, dy2 - dy1)
      ctx.setLineDash([])
    }
  }

  // 添加前景点
  const addForegroundPoint = (coords) => {
    promptPoints.value.push({
      x: coords.x,
      y: coords.y,
      label: 1
    })
  }

  // 添加背景点
  const addBackgroundPoint = (coords) => {
    promptPoints.value.push({
      x: coords.x,
      y: coords.y,
      label: 0
    })
  }

  // 移除点
  const removePoint = (index) => {
    promptPoints.value.splice(index, 1)
  }

  // 开始绘制框
  const startDrawBox = (coords) => {
    isDrawingBox.value = true
    boxStart.value = coords
    boxEnd.value = coords
    promptBox.value = null
  }

  // 更新绘制框
  const updateDrawBox = (coords) => {
    if (isDrawingBox.value) {
      boxEnd.value = coords
    }
  }

  // 完成绘制框
  const finishDrawBox = (coords) => {
    isDrawingBox.value = false
    
    const x1 = Math.min(boxStart.value.x, coords.x)
    const y1 = Math.min(boxStart.value.y, coords.y)
    const x2 = Math.max(boxStart.value.x, coords.x)
    const y2 = Math.max(boxStart.value.y, coords.y)
    
    if (x2 - x1 > 10 && y2 - y1 > 10) {
      promptBox.value = { x1, y1, x2, y2 }
    }
  }

  // 清空提示
  const clearPrompts = () => {
    promptPoints.value = []
    promptBox.value = null
    isDrawingBox.value = false
  }

  return {
    // 状态
    interactiveEnabled,
    interactionMode,
    promptPoints,
    promptBox,
    isDrawingBox,
    boxStart,
    boxEnd,
    
    // 方法
    getCanvasCoords,
    drawInteractionLayer,
    addForegroundPoint,
    addBackgroundPoint,
    removePoint,
    startDrawBox,
    updateDrawBox,
    finishDrawBox,
    clearPrompts
  }
}
