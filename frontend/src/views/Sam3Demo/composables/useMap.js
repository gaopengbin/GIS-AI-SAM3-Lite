/**
 * 地图功能 composable - 使用 Mapbox GL JS
 */
import { ref } from 'vue'
import mapboxgl from 'mapbox-gl'
import 'mapbox-gl/dist/mapbox-gl.css'

// Mapbox Access Token
const MAPBOX_TOKEN = 'pk.eyJ1IjoiZ2FvcGVuZ2JpbiIsImEiOiJjbWlhaDc2bmYweXJiMnRvYW9wZDB6cGM5In0.okkEIO7Vkx-q-jkv8k6a1A'

// 地物类型的 3D 样式配置
// baseHeight: 基础高度（米）
// heightMultiplier: 高度倍数（与置信度相乘）
// opacity: 透明度
// color: 3D模式专用颜色（更真实的颜色）
// floodLight: 是否启用泛光（模拟光照）
const category3DStyles = {
  // 建筑类 - 高拉伸，带建筑颜色
  '建筑物': { baseHeight: 20, heightMultiplier: 80, opacity: 0.92, color: '#c4b8a8', floodLight: true },
  '建筑': { baseHeight: 20, heightMultiplier: 80, opacity: 0.92, color: '#c4b8a8', floodLight: true },
  'building': { baseHeight: 20, heightMultiplier: 80, opacity: 0.92, color: '#c4b8a8', floodLight: true },
  '房屋': { baseHeight: 15, heightMultiplier: 50, opacity: 0.9, color: '#d4c4a8', floodLight: true },
  '厂房': { baseHeight: 25, heightMultiplier: 60, opacity: 0.88, color: '#8a9aa8', floodLight: true },
  '高楼': { baseHeight: 40, heightMultiplier: 120, opacity: 0.95, color: '#7aa4c8', floodLight: true },
  '商业建筑': { baseHeight: 30, heightMultiplier: 100, opacity: 0.95, color: '#6aadd8', floodLight: true },
  
  // 交通设施类 - 中等拉伸，混凝土色
  '桥梁': { baseHeight: 10, heightMultiplier: 30, opacity: 0.85, color: '#a0a0a0', floodLight: false },
  'bridge': { baseHeight: 10, heightMultiplier: 30, opacity: 0.85, color: '#a0a0a0', floodLight: false },
  '停车场': { baseHeight: 0.5, heightMultiplier: 2, opacity: 0.75, color: '#606060', floodLight: false },
  '机场': { baseHeight: 5, heightMultiplier: 15, opacity: 0.8, color: '#888888', floodLight: false },
  '港口': { baseHeight: 8, heightMultiplier: 20, opacity: 0.8, color: '#7a8a90', floodLight: false },
  
  // 道路类 - 极低拉伸，沥青色
  '道路': { baseHeight: 0.3, heightMultiplier: 1, opacity: 0.85, color: '#3a3a3a', floodLight: false },
  'road': { baseHeight: 0.3, heightMultiplier: 1, opacity: 0.85, color: '#3a3a3a', floodLight: false },
  '公路': { baseHeight: 0.3, heightMultiplier: 1, opacity: 0.85, color: '#4a4a4a', floodLight: false },
  '街道': { baseHeight: 0.2, heightMultiplier: 0.5, opacity: 0.85, color: '#505050', floodLight: false },
  
  // 水体类 - 水蓝色
  '水体': { baseHeight: 0, heightMultiplier: 0.5, opacity: 0.7, color: '#3a8fc2', floodLight: false },
  'water': { baseHeight: 0, heightMultiplier: 0.5, opacity: 0.7, color: '#3a8fc2', floodLight: false },
  '河流': { baseHeight: 0, heightMultiplier: 0.3, opacity: 0.7, color: '#4a9fd8', floodLight: false },
  '湖泊': { baseHeight: 0, heightMultiplier: 0.5, opacity: 0.7, color: '#2a7fb8', floodLight: false },
  
  // 植被类 - 绿色系
  '植被': { baseHeight: 2, heightMultiplier: 15, opacity: 0.8, color: '#4a8a4a', floodLight: false },
  'vegetation': { baseHeight: 2, heightMultiplier: 15, opacity: 0.8, color: '#4a8a4a', floodLight: false },
  '森林': { baseHeight: 5, heightMultiplier: 25, opacity: 0.85, color: '#2a6a3a', floodLight: false },
  '草地': { baseHeight: 0.5, heightMultiplier: 2, opacity: 0.75, color: '#6ab04a', floodLight: false },
  '农田': { baseHeight: 0.3, heightMultiplier: 1.5, opacity: 0.75, color: '#8ac070', floodLight: false },
  
  // 交通工具类 - 金属色
  '汽车': { baseHeight: 1.5, heightMultiplier: 2, opacity: 0.95, color: '#e04040', floodLight: true },
  'car': { baseHeight: 1.5, heightMultiplier: 2, opacity: 0.95, color: '#e04040', floodLight: true },
  '卡车': { baseHeight: 2.5, heightMultiplier: 4, opacity: 0.95, color: '#4080c0', floodLight: true },
  'truck': { baseHeight: 2.5, heightMultiplier: 4, opacity: 0.95, color: '#4080c0', floodLight: true },
  '公交车': { baseHeight: 3, heightMultiplier: 4, opacity: 0.95, color: '#f0a030', floodLight: true },
  'bus': { baseHeight: 3, heightMultiplier: 4, opacity: 0.95, color: '#f0a030', floodLight: true },
  '飞机': { baseHeight: 5, heightMultiplier: 15, opacity: 0.92, color: '#e0e0e0', floodLight: true },
  'airplane': { baseHeight: 5, heightMultiplier: 15, opacity: 0.92, color: '#e0e0e0', floodLight: true },
  '船舶': { baseHeight: 4, heightMultiplier: 12, opacity: 0.9, color: '#f0f0f0', floodLight: true },
  'ship': { baseHeight: 4, heightMultiplier: 12, opacity: 0.9, color: '#f0f0f0', floodLight: true },
  
  // 自然地物
  '山脉': { baseHeight: 50, heightMultiplier: 200, opacity: 0.85, color: '#8a7a6a', floodLight: false },
  '沙漠': { baseHeight: 0.5, heightMultiplier: 3, opacity: 0.75, color: '#d4c090', floodLight: false },
  '海滩': { baseHeight: 0.2, heightMultiplier: 1, opacity: 0.7, color: '#e8d8a0', floodLight: false },
  '岛屿': { baseHeight: 5, heightMultiplier: 30, opacity: 0.8, color: '#5a9a5a', floodLight: false },
  
  // 默认样式 - 使用分类颜色
  '_default': { baseHeight: 5, heightMultiplier: 30, opacity: 0.8, color: null, floodLight: false }
}

// 获取地物的 3D 样式
const get3DStyle = (category) => {
  const lowerCategory = (category || '').toLowerCase()
  
  // 先精确匹配
  if (category3DStyles[category]) {
    return category3DStyles[category]
  }
  
  // 再尝试小写匹配
  if (category3DStyles[lowerCategory]) {
    return category3DStyles[lowerCategory]
  }
  
  // 模糊匹配关键词
  for (const [key, style] of Object.entries(category3DStyles)) {
    if (key !== '_default' && (category.includes(key) || lowerCategory.includes(key.toLowerCase()))) {
      return style
    }
  }
  
  return category3DStyles['_default']
}

export function useMap() {
  // 地图相关状态
  const viewMode = ref('image')  // 'image' | 'map'
  const mapInitialized = ref(false)  // 地图是否已初始化
  const is3DMode = ref(false)  // 是否开启3D拉伸模式
  const extrusionHeight = ref(50)  // 拉伸高度（米）
  const imageLayerVisible = ref(true)  // 影像图层可见性
  let mapInstance = null
  let geojsonSourceId = 'geojson-source'
  let geojsonLayerId = 'geojson-fill-layer'
  let geojsonOutlineLayerId = 'geojson-outline-layer'
  let geojsonExtrusionLayerId = 'geojson-extrusion-layer'  // 3D拉伸图层
  let imageSourceId = 'raster-image'
  let imageLayerId = 'raster-layer'
  
  // 缓存的回调和数据，用于延迟加载
  let cachedGetCategoryColor = null
  let cachedBounds = null
  let cachedGeojsonData = null  // 缓存的 GeoJSON 数据用于 3D 切换
  let cachedImageUrl = null  // 缓存影像 URL
  let pendingGeojsonResult = null  // 待渲染的 GeoJSON 结果
  let pendingConfidenceRange = null  // 待处理的置信度范围
  let pendingCategoryVisibility = null  // 待处理的类别可见性

  // 检查地图是否已初始化
  const isMapInitialized = () => {
    return mapInstance !== null && mapInitialized.value
  }

  // 初始化地图
  const initMap = async (mapContainer, geoInfo, imageUrl, geojsonResult, getCategoryColor, confidenceRange, categoryVisibility) => {
    if (!mapContainer) return
    
    // 如果地图已经初始化，只需要刷新大小和更新数据
    if (mapInstance && mapInitialized.value) {
      console.log('地图已初始化，跳过重复初始化')
      mapInstance.resize()
      // 如果有新的 GeoJSON 数据，更新它
      if (geojsonResult) {
        updateMapGeoJson(geojsonResult, getCategoryColor, confidenceRange, categoryVisibility)
      }
      return
    }
    
    // 缓存回调和待渲染的数据
    cachedGetCategoryColor = getCategoryColor
    cachedImageUrl = imageUrl
    pendingGeojsonResult = geojsonResult  // 缓存 GeoJSON 以便在 load 事件中使用
    pendingConfidenceRange = confidenceRange
    pendingCategoryVisibility = categoryVisibility
    
    // 设置 Mapbox token
    mapboxgl.accessToken = MAPBOX_TOKEN
    
    // 计算初始中心点和边界
    let center = [120, 30]  // 默认中国中心
    let zoom = 4
    let bounds = null
    
    if (geoInfo?.bounds_wgs84) {
      const b = geoInfo.bounds_wgs84
      bounds = [
        [b.min_lon, b.min_lat],  // 西南角 [lng, lat]
        [b.max_lon, b.max_lat]   // 东北角 [lng, lat]
      ]
      center = [
        (b.min_lon + b.max_lon) / 2,
        (b.min_lat + b.max_lat) / 2
      ]
    } else if (geoInfo?.bounds) {
      const b = geoInfo.bounds
      if (b.min_x >= -180 && b.max_x <= 180 && b.min_y >= -90 && b.max_y <= 90) {
        bounds = [
          [b.min_x, b.min_y],
          [b.max_x, b.max_y]
        ]
        center = [
          (b.min_x + b.max_x) / 2,
          (b.min_y + b.max_y) / 2
        ]
      }
    }
    
    cachedBounds = bounds
    
    // 创建地图
    mapInstance = new mapboxgl.Map({
      container: mapContainer,
      style: 'mapbox://styles/mapbox/satellite-streets-v12',  // 卫星+街道混合底图
      center: center,
      zoom: zoom,
      maxZoom: 22,
      minZoom: 1,
      attributionControl: true,
      preserveDrawingBuffer: true  // 允许截图
    })
    
    // 添加导航控件
    mapInstance.addControl(new mapboxgl.NavigationControl(), 'top-right')
    
    // 添加比例尺
    mapInstance.addControl(new mapboxgl.ScaleControl({
      maxWidth: 100,
      unit: 'metric'
    }), 'bottom-left')
    
    // 等待地图加载完成
    mapInstance.on('load', () => {
      console.log('Mapbox GL 地图加载完成')
      mapInitialized.value = true
      
      // 强制刷新地图尺寸，确保从 v-show:none 切换后正确渲染
      mapInstance.resize()
      
      // 如果有边界，直接定位（不使用动画）
      if (bounds) {
        mapInstance.fitBounds(bounds, {
          padding: 50,
          maxZoom: 18,
          animate: false  // 第一次直接定位，不飞过去
        })
        
        // 添加栅格图像叠加
        if (cachedImageUrl) {
          addImageOverlay(cachedImageUrl, bounds)
        }
      }
      
      // 如果有缓存的 GeoJSON 结果，延迟加载以确保地图完全就绪
      if (pendingGeojsonResult && pendingGeojsonResult.features?.length > 0) {
        const geojsonToLoad = pendingGeojsonResult
        const colorFunc = cachedGetCategoryColor
        const confRange = pendingConfidenceRange
        const catVisibility = pendingCategoryVisibility
        
        // 清除缓存（在异步操作前清除，避免重复加载）
        pendingGeojsonResult = null
        pendingConfidenceRange = null
        pendingCategoryVisibility = null
        
        // 使用 requestAnimationFrame 确保地图渲染完成后再加载 GeoJSON
        requestAnimationFrame(() => {
          console.log('初始化地图时加载 GeoJSON:', geojsonToLoad.features?.length, '个要素')
          updateMapGeoJson(geojsonToLoad, colorFunc, confRange, catVisibility)
        })
      } else {
        // 清除缓存
        pendingGeojsonResult = null
        pendingConfidenceRange = null
        pendingCategoryVisibility = null
      }
    })
    
    // 添加点击事件
    mapInstance.on('click', geojsonLayerId, (e) => {
      if (e.features && e.features.length > 0) {
        const feature = e.features[0]
        const props = feature.properties || {}
        const category = props.label || props.category || 'unknown'
        const confidence = ((props.confidence || props.score || 0) * 100).toFixed(1)
        const area = props.area_pixels || props.area_sqm || 'N/A'
        
        new mapboxgl.Popup()
          .setLngLat(e.lngLat)
          .setHTML(`
            <div style="min-width: 120px; padding: 8px;">
              <strong style="font-size: 14px;">${category}</strong><br/>
              <span style="color: #666;">置信度: ${confidence}%</span><br/>
              <span style="color: #666;">面积: ${area}</span>
            </div>
          `)
          .addTo(mapInstance)
      }
    })
    
    // 鼠标悬停效果
    mapInstance.on('mouseenter', geojsonLayerId, () => {
      mapInstance.getCanvas().style.cursor = 'pointer'
    })
    
    mapInstance.on('mouseleave', geojsonLayerId, () => {
      mapInstance.getCanvas().style.cursor = ''
    })
  }

  // 添加图像叠加层
  const addImageOverlay = (imageUrl, bounds) => {
    if (!mapInstance) return
    
    // 移除已存在的图像层
    if (mapInstance.getLayer(imageLayerId)) {
      mapInstance.removeLayer(imageLayerId)
    }
    if (mapInstance.getSource(imageSourceId)) {
      mapInstance.removeSource(imageSourceId)
    }
    
    // 添加图像源
    mapInstance.addSource(imageSourceId, {
      type: 'image',
      url: imageUrl,
      coordinates: [
        [bounds[0][0], bounds[1][1]],  // 左上
        [bounds[1][0], bounds[1][1]],  // 右上
        [bounds[1][0], bounds[0][1]],  // 右下
        [bounds[0][0], bounds[0][1]]   // 左下
      ]
    })
    
    // 添加图像层
    mapInstance.addLayer({
      id: imageLayerId,
      type: 'raster',
      source: imageSourceId,
      paint: {
        'raster-opacity': imageLayerVisible.value ? 0.7 : 0
      }
    })
  }

  // 切换影像图层可见性
  const toggleImageLayer = (visible) => {
    imageLayerVisible.value = visible
    if (!mapInstance || !mapInstance.getLayer(imageLayerId)) return
    
    mapInstance.setPaintProperty(imageLayerId, 'raster-opacity', visible ? 0.7 : 0)
  }

  // 更新地图上的 GeoJSON
  const updateMapGeoJson = (geojsonResult, getCategoryColor, confidenceRange, categoryVisibility) => {
    console.log('updateMapGeoJson 被调用:', {
      hasMap: !!mapInstance,
      hasGeoJson: !!geojsonResult,
      featureCount: geojsonResult?.features?.length,
      is3D: is3DMode.value
    })
    
    if (!mapInstance) {
      console.warn('地图实例不存在，无法更新 GeoJSON')
      return
    }
    
    // 等待地图加载完成
    if (!mapInstance.isStyleLoaded()) {
      mapInstance.once('style.load', () => {
        updateMapGeoJson(geojsonResult, getCategoryColor, confidenceRange, categoryVisibility)
      })
      return
    }
    
    // 移除已存在的图层
    if (mapInstance.getLayer(geojsonLayerId)) {
      mapInstance.removeLayer(geojsonLayerId)
    }
    if (mapInstance.getLayer(geojsonOutlineLayerId)) {
      mapInstance.removeLayer(geojsonOutlineLayerId)
    }
    if (mapInstance.getLayer(geojsonExtrusionLayerId)) {
      mapInstance.removeLayer(geojsonExtrusionLayerId)
    }
    if (mapInstance.getSource(geojsonSourceId)) {
      mapInstance.removeSource(geojsonSourceId)
    }
    
    if (!geojsonResult?.features?.length) {
      console.warn('GeoJSON 结果为空')
      return
    }
    
    // 缓存 getCategoryColor 用于3D切换
    cachedGetCategoryColor = getCategoryColor
    
    // 过滤要素
    let filteredFeatures = geojsonResult.features
    
    if (confidenceRange && categoryVisibility) {
      filteredFeatures = geojsonResult.features.filter(feature => {
        const props = feature.properties || {}
        const confidence = (props.confidence || 0) * 100
        const category = props.label || props.category || 'unknown'
        
        if (confidence < confidenceRange[0] || confidence > confidenceRange[1]) {
          return false
        }
        
        if (categoryVisibility[category] === false) {
          return false
        }
        
        return true
      })
    }
    
    console.log('过滤后要素数:', filteredFeatures.length)
    
    if (filteredFeatures.length === 0) return
    
    // 为每个要素添加颜色属性和拉伸高度（根据地物类型）
    const coloredFeatures = filteredFeatures.map((feature, index) => {
      const props = feature.properties || {}
      const category = props.label || props.category || 'unknown'
      
      // 获取地物类型的 3D 样式
      const style3D = get3DStyle(category)
      const confidence = props.confidence || props.score || 0.5
      
      // 2D模式使用分类颜色，3D模式优先使用地物类型专用颜色
      const baseColor = getCategoryColor ? getCategoryColor(category) : '#8b5cf6'
      const displayColor = is3DMode.value && style3D.color ? style3D.color : baseColor
      
      // 计算拉伸高度：基础高度 + 高度倍数 * 置信度
      const height = style3D.baseHeight + style3D.heightMultiplier * confidence
      
      return {
        ...feature,
        properties: {
          ...props,
          _color: displayColor,
          _baseColor: baseColor,  // 保存原始分类颜色
          _index: index,
          _height: height,
          _opacity: style3D.opacity,
          _category: category,
          _floodLight: style3D.floodLight ? 1 : 0
        }
      }
    })
    
    // 缓存处理后的 GeoJSON 数据
    cachedGeojsonData = {
      type: 'FeatureCollection',
      features: coloredFeatures
    }
    
    try {
      // 添加 GeoJSON 源
      mapInstance.addSource(geojsonSourceId, {
        type: 'geojson',
        data: cachedGeojsonData
      })
      
      if (is3DMode.value) {
        // 设置3D光照效果（使用新的 setLights API）
        try {
          mapInstance.setLights([{
            id: 'flat-light',
            type: 'flat',
            properties: {
              color: 'white',
              intensity: 0.4
            }
          }])
        } catch (e) {
          console.warn('setLights 不可用')
        }
        
        // 3D 拉伸模式 - 使用每个要素的样式配置
        mapInstance.addLayer({
          id: geojsonExtrusionLayerId,
          type: 'fill-extrusion',
          source: geojsonSourceId,
          paint: {
            'fill-extrusion-color': ['get', '_color'],
            'fill-extrusion-height': ['get', '_height'],
            'fill-extrusion-base': 0,
            'fill-extrusion-opacity': 0.85,  // 不支持数据表达式，使用固定值
            'fill-extrusion-vertical-gradient': true,  // 垂直渐变效果
            // 环境光遮蔽效果
            'fill-extrusion-ambient-occlusion-intensity': 0.3,
            'fill-extrusion-ambient-occlusion-radius': 3
          }
        })
        
        // 设置3D视角
        mapInstance.easeTo({
          pitch: 60,
          bearing: -20,
          duration: 1000
        })
      } else {
        // 2D 模式
        // 添加填充层
        mapInstance.addLayer({
          id: geojsonLayerId,
          type: 'fill',
          source: geojsonSourceId,
          paint: {
            'fill-color': ['get', '_color'],
            'fill-opacity': 0.5
          }
        })
        
        // 添加轮廓层
        mapInstance.addLayer({
          id: geojsonOutlineLayerId,
          type: 'line',
          source: geojsonSourceId,
          paint: {
            'line-color': ['get', '_color'],
            'line-width': 2,
            'line-opacity': 0.9
          }
        })
      }
      
      console.log('GeoJSON 图层已添加到地图，3D模式:', is3DMode.value)
      
      // 自动缩放到 GeoJSON 边界 - 使用迭代而非递归避免栈溢出
      const allCoords = []
      coloredFeatures.forEach(feature => {
        if (!feature.geometry?.coordinates) return
        
        // 使用栈迭代提取坐标，避免大数据量时递归栈溢出
        const stack = [feature.geometry.coordinates]
        while (stack.length > 0) {
          const current = stack.pop()
          if (!current || current.length === 0) continue
          
          // 检查是否是坐标点 [lng, lat]
          if (typeof current[0] === 'number' && typeof current[1] === 'number') {
            allCoords.push(current)
          } else if (Array.isArray(current[0])) {
            // 是数组的数组，继续展开
            for (let i = 0; i < current.length; i++) {
              stack.push(current[i])
            }
          }
        }
      })
      
      if (allCoords.length > 0) {
        // 使用循环计算边界，避免对大数组使用 spread 操作符
        let minLng = Infinity, maxLng = -Infinity
        let minLat = Infinity, maxLat = -Infinity
        
        for (let i = 0; i < allCoords.length; i++) {
          const lng = allCoords[i][0]
          const lat = allCoords[i][1]
          if (lng < minLng) minLng = lng
          if (lng > maxLng) maxLng = lng
          if (lat < minLat) minLat = lat
          if (lat > maxLat) maxLat = lat
        }
        
        const bounds = [
          [minLng, minLat],
          [maxLng, maxLat]
        ]
        
        // 第一次加载直接定位，不使用动画
        mapInstance.fitBounds(bounds, {
          padding: 50,
          maxZoom: 18,
          animate: false
        })
      }
    } catch (e) {
      console.error('创建 GeoJSON 图层失败:', e)
    }
  }

  // 销毁地图
  const destroyMap = () => {
    if (mapInstance) {
      mapInstance.remove()
      mapInstance = null
    }
    mapInitialized.value = false
    cachedGetCategoryColor = null
    cachedBounds = null
  }

  // 刷新地图大小（当容器大小变化时调用）
  const resizeMap = () => {
    if (mapInstance) {
      mapInstance.resize()
    }
  }

  // 切换底图样式
  const setMapStyle = (style) => {
    if (!mapInstance) return
    
    const styles = {
      'satellite': 'mapbox://styles/mapbox/satellite-v9',
      'satellite-streets': 'mapbox://styles/mapbox/satellite-streets-v12',
      'streets': 'mapbox://styles/mapbox/streets-v12',
      'outdoors': 'mapbox://styles/mapbox/outdoors-v12',
      'light': 'mapbox://styles/mapbox/light-v11',
      'dark': 'mapbox://styles/mapbox/dark-v11'
    }
    
    if (styles[style]) {
      // 保存当前的 GeoJSON 数据和边界
      const savedGeojsonData = cachedGeojsonData
      const savedBounds = cachedBounds
      
      mapInstance.setStyle(styles[style])
      
      // 样式加载完成后重新添加 GeoJSON 图层
      mapInstance.once('style.load', () => {
        console.log('底图切换完成，重新加载图层')
        
        // 重新添加图像叠加层
        if (cachedImageUrl && savedBounds) {
          addImageOverlay(cachedImageUrl, savedBounds)
          console.log('影像图层已重新加载')
        }
        
        // 重新添加 GeoJSON 图层
        if (savedGeojsonData && savedGeojsonData.features?.length > 0) {
          try {
            mapInstance.addSource(geojsonSourceId, {
              type: 'geojson',
              data: savedGeojsonData
            })
            
            if (is3DMode.value) {
              // 3D 模式
              try {
                mapInstance.setLights([{
                  id: 'flat-light',
                  type: 'flat',
                  properties: {
                    color: 'white',
                    intensity: 0.4
                  }
                }])
              } catch (e) {
                console.warn('setLights 不可用')
              }
              
              mapInstance.addLayer({
                id: geojsonExtrusionLayerId,
                type: 'fill-extrusion',
                source: geojsonSourceId,
                paint: {
                  'fill-extrusion-color': ['get', '_color'],
                  'fill-extrusion-height': ['get', '_height'],
                  'fill-extrusion-base': 0,
                  'fill-extrusion-opacity': 0.85,
                  'fill-extrusion-vertical-gradient': true,
                  'fill-extrusion-ambient-occlusion-intensity': 0.3,
                  'fill-extrusion-ambient-occlusion-radius': 3
                }
              })
            } else {
              // 2D 模式
              mapInstance.addLayer({
                id: geojsonLayerId,
                type: 'fill',
                source: geojsonSourceId,
                paint: {
                  'fill-color': ['get', '_color'],
                  'fill-opacity': 0.5
                }
              })
              
              mapInstance.addLayer({
                id: geojsonOutlineLayerId,
                type: 'line',
                source: geojsonSourceId,
                paint: {
                  'line-color': ['get', '_color'],
                  'line-width': 2,
                  'line-opacity': 0.9
                }
              })
            }
            
            console.log('GeoJSON 图层已重新加载')
          } catch (e) {
            console.error('重新添加 GeoJSON 图层失败:', e)
          }
        }
      })
    }
  }

  // 切换3D模式
  const toggle3D = () => {
    is3DMode.value = !is3DMode.value
    console.log('切换3D模式:', is3DMode.value)
    
    if (!mapInstance || !cachedGeojsonData) {
      console.warn('地图实例或GeoJSON数据不存在')
      return
    }
    
    // 等待地图加载完成
    if (!mapInstance.isStyleLoaded()) {
      mapInstance.once('style.load', toggle3D)
      return
    }
    
    // 移除已存在的图层
    if (mapInstance.getLayer(geojsonLayerId)) {
      mapInstance.removeLayer(geojsonLayerId)
    }
    if (mapInstance.getLayer(geojsonOutlineLayerId)) {
      mapInstance.removeLayer(geojsonOutlineLayerId)
    }
    if (mapInstance.getLayer(geojsonExtrusionLayerId)) {
      mapInstance.removeLayer(geojsonExtrusionLayerId)
    }
    
    if (is3DMode.value) {
      // 需要重新处理要素颜色（3D模式使用地物专用颜色）
      if (cachedGeojsonData && cachedGetCategoryColor) {
        const updatedFeatures = cachedGeojsonData.features.map(feature => {
          const props = feature.properties || {}
          const category = props._category || props.label || props.category || 'unknown'
          const style3D = get3DStyle(category)
          // 3D模式使用地物类型专用颜色
          const displayColor = style3D.color || props._baseColor || props._color
          
          return {
            ...feature,
            properties: {
              ...props,
              _color: displayColor
            }
          }
        })
        
        cachedGeojsonData.features = updatedFeatures
        mapInstance.getSource(geojsonSourceId).setData(cachedGeojsonData)
      }
      
      // 设置3D光照效果（使用新的 setLights API）
      try {
        mapInstance.setLights([{
          id: 'flat-light',
          type: 'flat',
          properties: {
            color: 'white',
            intensity: 0.4
          }
        }])
      } catch (e) {
        // 回退到旧 API
        console.warn('setLights 不可用，回退到 setLight')
      }
      
      // 切换到3D拉伸模式 - 使用每个要素的样式配置
      mapInstance.addLayer({
        id: geojsonExtrusionLayerId,
        type: 'fill-extrusion',
        source: geojsonSourceId,
        paint: {
          'fill-extrusion-color': ['get', '_color'],
          'fill-extrusion-height': ['get', '_height'],
          'fill-extrusion-base': 0,
          'fill-extrusion-opacity': 0.85,  // 不支持数据表达式，使用固定值
          'fill-extrusion-vertical-gradient': true,
          'fill-extrusion-ambient-occlusion-intensity': 0.3,
          'fill-extrusion-ambient-occlusion-radius': 3
        }
      })
      
      // 设置3D视角
      mapInstance.easeTo({
        pitch: 60,
        bearing: -20,
        duration: 1000
      })
    } else {
      // 切换回2D模式 - 恢复分类颜色
      if (cachedGeojsonData) {
        const updatedFeatures = cachedGeojsonData.features.map(feature => {
          const props = feature.properties || {}
          // 恢复原始分类颜色
          const displayColor = props._baseColor || props._color
          
          return {
            ...feature,
            properties: {
              ...props,
              _color: displayColor
            }
          }
        })
        
        cachedGeojsonData.features = updatedFeatures
        mapInstance.getSource(geojsonSourceId).setData(cachedGeojsonData)
      }
      
      // 重置光照（使用新的 setLights API）
      try {
        mapInstance.setLights([{
          id: 'flat-light',
          type: 'flat',
          properties: {
            color: 'white',
            intensity: 0.2
          }
        }])
      } catch (e) {
        // 回退到旧 API
        console.warn('setLights 不可用，回退到 setLight')
      }
      
      // 切换回2D模式
      mapInstance.addLayer({
        id: geojsonLayerId,
        type: 'fill',
        source: geojsonSourceId,
        paint: {
          'fill-color': ['get', '_color'],
          'fill-opacity': 0.5
        }
      })
      
      mapInstance.addLayer({
        id: geojsonOutlineLayerId,
        type: 'line',
        source: geojsonSourceId,
        paint: {
          'line-color': ['get', '_color'],
          'line-width': 2,
          'line-opacity': 0.9
        }
      })
      
      // 恢复2D视角
      mapInstance.easeTo({
        pitch: 0,
        bearing: 0,
        duration: 1000
      })
    }
  }

  // 设置拉伸高度倍数（整体缩放）
  const setExtrusionHeight = (heightScale) => {
    extrusionHeight.value = heightScale
    
    if (!mapInstance || !is3DMode.value) return
    
    // 更新高度需要重新计算 GeoJSON 数据中的高度属性
    if (cachedGeojsonData && mapInstance.getSource(geojsonSourceId)) {
      const updatedFeatures = cachedGeojsonData.features.map(feature => {
        const props = feature.properties || {}
        const category = props._category || props.label || props.category || 'unknown'
        const confidence = props.confidence || props.score || 0.5
        
        // 获取地物类型的 3D 样式并应用缩放
        const style3D = get3DStyle(category)
        const newHeight = (style3D.baseHeight + style3D.heightMultiplier * confidence) * (heightScale / 50)
        
        return {
          ...feature,
          properties: {
            ...props,
            _height: newHeight
          }
        }
      })
      
      cachedGeojsonData.features = updatedFeatures
      mapInstance.getSource(geojsonSourceId).setData(cachedGeojsonData)
    }
  }

  return {
    viewMode,
    mapInitialized,
    is3DMode,
    extrusionHeight,
    imageLayerVisible,
    isMapInitialized,
    initMap,
    updateMapGeoJson,
    destroyMap,
    resizeMap,
    setMapStyle,
    toggle3D,
    setExtrusionHeight,
    toggleImageLayer
  }
}
