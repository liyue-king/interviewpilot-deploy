<script setup>
// App shell — Neo-Professional 深色背景
</script>

<template>
  <div class="app-root">
    <router-view v-slot="{ Component }">
      <transition name="page" mode="out-in">
        <component :is="Component" />
      </transition>
    </router-view>
  </div>
</template>

<style scoped>
.app-root {
  position: relative;
  min-height: 100vh;
  background: var(--bg-base);
  color: var(--text-primary);
}

/* 全局背景光晕 */
.app-root::before {
  content: '';
  position: fixed;
  top: -20%;
  left: -10%;
  width: 50%;
  height: 60%;
  background: radial-gradient(ellipse, rgba(99, 102, 241, 0.08), transparent 70%);
  filter: blur(100px);
  pointer-events: none;
  z-index: 0;
}

.app-root > :deep(*) {
  position: relative;
  z-index: 1;
}
</style>
