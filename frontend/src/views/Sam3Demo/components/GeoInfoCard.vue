<template>
  <div class="geo-info-card">
    <div class="geo-info-header">
      <el-icon><Location /></el-icon>
      <span>GeoTIFF 信息</span>
    </div>
    <div class="geo-info-content">
      <div class="geo-info-item">
        <span class="label">坐标系:</span>
        <span class="value">{{ geoInfo.crs || '未知' }}</span>
      </div>
      <div class="geo-info-item" v-if="geoInfo.resolution">
        <span class="label">分辨率:</span>
        <span class="value">{{ geoInfo.resolution.pixel_size_display }} {{ geoInfo.resolution.unit }}</span>
        <span class="value-sub" v-if="geoInfo.resolution.pixel_size_m">({{ geoInfo.resolution.pixel_size_m }}m)</span>
      </div>
      <div class="geo-info-item" v-if="geoInfo.original_size">
        <span class="label">尺寸:</span>
        <span class="value">{{ geoInfo.original_size.width }} × {{ geoInfo.original_size.height }} px</span>
      </div>
      <div class="geo-info-item" v-else-if="geoInfo.size">
        <span class="label">尺寸:</span>
        <span class="value">{{ geoInfo.size.width }} × {{ geoInfo.size.height }} px</span>
      </div>
      <div class="geo-info-item" v-if="geoInfo.resolution?.recommended_tile_size">
        <span class="label">推荐分块:</span>
        <span class="value">{{ geoInfo.resolution.recommended_tile_size }}px</span>
        <span class="value-sub">(覆盖 {{ geoInfo.resolution.ground_coverage_m }}m)</span>
      </div>
      <div class="geo-info-item" v-if="geoInfo.bounds">
        <span class="label">范围:</span>
        <span class="value small">
          {{ geoInfo.bounds.min_x?.toFixed(2) }}, {{ geoInfo.bounds.min_y?.toFixed(2) }} - 
          {{ geoInfo.bounds.max_x?.toFixed(2) }}, {{ geoInfo.bounds.max_y?.toFixed(2) }}
        </span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { Location } from '@element-plus/icons-vue'

defineProps({
  geoInfo: {
    type: Object,
    required: true
  }
})
</script>

<style scoped>
.geo-info-card {
  margin-top: 12px;
  padding: 12px;
  background: linear-gradient(135deg, rgba(34, 197, 94, 0.15), rgba(34, 197, 94, 0.05));
  border: 1px solid rgba(34, 197, 94, 0.3);
  border-radius: 10px;
}

.geo-info-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 10px;
  color: #22c55e;
  font-weight: 600;
  font-size: 13px;
}

.geo-info-content {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.geo-info-item {
  display: flex;
  flex-wrap: wrap;
  font-size: 11px;
  gap: 4px;
}

.geo-info-item .label {
  color: #64748b;
  min-width: 60px;
}

.geo-info-item .value {
  color: #f1f5f9;
  word-break: break-all;
}

.geo-info-item .value.small {
  font-size: 10px;
}

.geo-info-item .value-sub {
  color: #94a3b8;
  font-size: 10px;
}
</style>
