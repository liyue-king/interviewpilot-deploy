import api from './request'

export function register(data) { return api.post('/user/register', data) }
export function login(data) { return api.post('/user/login', data) }
export function getUserInfo() { return api.get('/user/info') }
export function sendVerifyCode(email) { return api.post('/user/send-verify-code', { email }) }
export function sendForgotPasswordCode(email) { return api.post('/user/forgot-password/send-code', { email }) }
export function resetPasswordByCode(data) { return api.post('/user/forgot-password/reset', data) }
export function checkUserExists(params) { return api.get('/user/check', { params }) }
export function changePassword(data) { return api.put('/user/password', data) }
export function updateProfile(data) { return api.put('/user/profile', data) }
export function uploadAvatar(file) {
  const formData = new FormData()
  formData.append('file', file)
  return api.post('/user/avatar', formData, { headers: { 'Content-Type': 'multipart/form-data' } })
}
export function changePasswordSimple(data) { return api.put('/user/password-simple', data) }

export function getInterviewerProfiles() { return api.get('/interview/profiles') }
export function startInterview(data) { return api.post('/interview/start', data) }
export function submitAnswer(data) { return api.post('/interview/answer', data) }
export function getInterviewStatus(interviewId) { return api.get(`/interview/status/${interviewId}`) }
export function endInterview(interviewId) { return api.post(`/interview/end/${interviewId}`) }

export function transcribeAudio(audioBlob) {
  const formData = new FormData()
  formData.append('file', audioBlob, 'recording.wav')
  return api.post('/interview/transcribe', formData, { headers: { 'Content-Type': 'multipart/form-data' } })
}
export function synthesizeSpeech(text) { return api.post('/interview/synthesize', { text }) }

// ── 简历面试模块 ──
export function uploadResume(file, difficulty) {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('difficulty', difficulty)
  return api.post('/resume/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 120000, // LLM 提取题目耗时较长
  })
}
export function getResumeList() { return api.get('/resume/list') }
export function startResumeInterview(resumeId) { return api.post('/resume/interview/start', { resume_id: resumeId }) }
export function getResumeWsUrl(sessionId) {
  const token = localStorage.getItem('token')
  const proto = location.protocol === 'https:' ? 'wss' : 'ws'
  return `${proto}://${location.host}/api/v1/resume/ws/${sessionId}?token=${encodeURIComponent(token || '')}`
}

// ── 人事面试模块 ──
export function startHrInterview(data) {
  return api.post('/hr/start', data, { timeout: 120000 })
}
export function getHrIntro(sessionId) { return api.get(`/hr/${sessionId}/intro`) }
export function completeHrReading(sessionId) { return api.post(`/hr/${sessionId}/reading-complete`) }
export function getHrWsUrl(sessionId) {
  const token = localStorage.getItem('token')
  const proto = location.protocol === 'https:' ? 'wss' : 'ws'
  return `${proto}://${location.host}/api/v1/hr/ws/${sessionId}?token=${encodeURIComponent(token || '')}`
}

export function getReport(interviewId) { return api.get(`/report/${interviewId}`) }
export function getHistoryList(params) { return api.get('/report/history', { params }) }
export function retrainInterview(interviewId) { return api.post(`/report/${interviewId}/retrain`) }
export function deleteReport(interviewId) { return api.delete(`/report/${interviewId}`) }
export function markWeakPointLearned(interviewId, index) { return api.put(`/report/${interviewId}/weak-point/${index}/learned`) }
export function getQuestionAnswer(questionId) { return api.get(`/report/question/${questionId}/answer`) }

export function getTrend() { return api.get('/stats/trend') }
export function getAbilityRadar() { return api.get('/stats/ability-radar') }
export function getWeaknessCloud() { return api.get('/stats/weakness-cloud') }

export function createPayment(data) { return api.post('/pay/create', data) }
export function getPaymentHistory() { return api.get('/pay/history') }
export function getPaymentStatus(orderNo) { return api.get(`/pay/status/${orderNo}`) }
export function queryPaymentStatus(orderNo) { return api.post(`/pay/query/${orderNo}`) }
export function continuePayment(orderNo) { return api.post(`/pay/continue/${orderNo}`) }
export function getSandboxUser() { return api.get('/pay/sandbox-user') }

export function getAdminUsers(params) { return api.get('/admin/users', { params }) }
export function toggleMember(userId) { return api.put(`/admin/users/${userId}/member`) }
export function toggleAdmin(userId) { return api.put(`/admin/users/${userId}/admin`) }

export function chatWithAssistant(data) { return api.post('/assistant/chat', data) }
export function getAssistantHistory() { return api.get('/assistant/history') }
export function clearAssistantHistory() { return api.delete('/assistant/history') }
