<template>
  <canvas ref="canvasRef" class="shader-canvas"></canvas>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'

const canvasRef = ref(null)
let gl = null
let animFrameId = null

onMounted(() => {
  const canvas = canvasRef.value
  if (!canvas) return

  gl = canvas.getContext('webgl') || canvas.getContext('experimental-webgl')
  if (!gl) return

  function syncSize() {
    const w = canvas.clientWidth || window.innerWidth
    const h = canvas.clientHeight || window.innerHeight
    if (canvas.width !== w || canvas.height !== h) {
      canvas.width = w
      canvas.height = h
    }
  }

  syncSize()
  window.addEventListener('resize', syncSize)

  const vsSource = `attribute vec2 a_position;
varying vec2 v_texCoord;
void main() {
  v_texCoord = a_position * 0.5 + 0.5;
  gl_Position = vec4(a_position, 0.0, 1.0);
}`

  const fsSource = `precision highp float;
varying vec2 v_texCoord;
uniform float u_time;
uniform vec2 u_resolution;

void main() {
    vec2 uv = v_texCoord;
    vec2 p = uv * 2.0 - 1.0;
    p.x *= u_resolution.x / u_resolution.y;

    float color = 0.0;
    for(float i = 1.0; i < 4.0; i++){
        p.x += 0.3 / i * sin(i * 3.0 * p.y + u_time * 0.5);
        p.y += 0.3 / i * cos(i * 3.0 * p.x + u_time * 0.5);
    }

    vec3 baseColor = vec3(0.059, 0.067, 0.09);
    vec3 accentColor = vec3(0.424, 0.388, 1.0);

    float mask = length(p) * 0.3;
    vec3 finalColor = mix(baseColor, accentColor, 0.15 / mask);

    gl_FragColor = vec4(finalColor * 0.4, 1.0);
}`

  function compileShader(src, type) {
    const s = gl.createShader(type)
    gl.shaderSource(s, src)
    gl.compileShader(s)
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) {
      console.error(gl.getShaderInfoLog(s))
      return null
    }
    return s
  }

  const vs = compileShader(vsSource, gl.VERTEX_SHADER)
  const fs = compileShader(fsSource, gl.FRAGMENT_SHADER)
  if (!vs || !fs) return

  const prog = gl.createProgram()
  gl.attachShader(prog, vs)
  gl.attachShader(prog, fs)
  gl.linkProgram(prog)
  gl.useProgram(prog)

  const buf = gl.createBuffer()
  gl.bindBuffer(gl.ARRAY_BUFFER, buf)
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW)

  const posLoc = gl.getAttribLocation(prog, 'a_position')
  gl.enableVertexAttribArray(posLoc)
  gl.vertexAttribPointer(posLoc, 2, gl.FLOAT, false, 0, 0)

  const uTime = gl.getUniformLocation(prog, 'u_time')
  const uRes = gl.getUniformLocation(prog, 'u_resolution')

  function render(t) {
    syncSize()
    gl.viewport(0, 0, canvas.width, canvas.height)
    gl.uniform1f(uTime, t * 0.001)
    gl.uniform2f(uRes, canvas.width, canvas.height)
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4)
    animFrameId = requestAnimationFrame(render)
  }
  render(0)

  onUnmounted(() => {
    window.removeEventListener('resize', syncSize)
    if (animFrameId) cancelAnimationFrame(animFrameId)
  })
})
</script>

<style scoped>
.shader-canvas {
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  z-index: 0;
  pointer-events: none;
  opacity: 0.4;
}
</style>
