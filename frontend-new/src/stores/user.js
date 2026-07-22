import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { getUserInfo } from '@/api'

export const useUserStore = defineStore('user', () => {
  const token = ref(localStorage.getItem('token') || '')
  const user = ref(JSON.parse(localStorage.getItem('user') || 'null'))

  const isAdmin = computed(() => !!user.value?.is_admin)
  const isMember = computed(() => !!user.value?.is_member)
  const isLoggedIn = computed(() => !!token.value)
  const username = computed(() => user.value?.username || '')
  const email = computed(() => user.value?.email || '')
  const avatar = computed(() => {
    const a = user.value?.avatar
    if (!a) return ''
    if (a.startsWith('http')) return a
    return 'http://localhost:8001' + a
  })
  const interviewCount = computed(() => user.value?.interview_count || 0)
  const avgScore = computed(() => user.value?.avg_score ?? '--')
  const highestScore = computed(() => user.value?.highest_score ?? '--')

  function setAuth(newToken, newUser) {
    token.value = newToken
    user.value = newUser
    localStorage.setItem('token', newToken)
    localStorage.setItem('user', JSON.stringify(newUser))
  }

  function clearAuth() {
    token.value = ''
    user.value = null
    localStorage.removeItem('token')
    localStorage.removeItem('user')
  }

  async function fetchUserInfo() {
    try {
      const res = await getUserInfo()
      user.value = res.data
      localStorage.setItem('user', JSON.stringify(res.data))
    } catch (e) {
      console.error('获取用户信息失败', e)
    }
  }

  function patchUser(partial) {
    user.value = { ...user.value, ...partial }
    localStorage.setItem('user', JSON.stringify(user.value))
  }

  return {
    token, user, isLoggedIn, isAdmin, isMember, username, email, avatar,
    interviewCount, avgScore, highestScore,
    setAuth, clearAuth, fetchUserInfo, patchUser,
  }
})
