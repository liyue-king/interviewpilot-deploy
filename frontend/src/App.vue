<script setup>
// App shell — warm paper background, no shader
</script>

<template>
  <div class="app-root">
    <router-view />
  </div>
</template>

<style scoped>
.app-root {
  position: relative;
  min-height: 100vh;
  background: #F5F0E8;
}

html, body {
  background: #F5F0E8 !important;
  margin: 0;
  padding: 0;
}

#app {
  background: #F5F0E8;
  min-height: 100vh;
}
</style>
