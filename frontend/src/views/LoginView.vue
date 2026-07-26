<template>
  <div class="login-page" dir="rtl">
    <div class="card-shake-wrapper" :class="{ 'shake-active': shouldShake }">
      <div class="login-card">
        <div class="login-header">
          <svg class="login-logo" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">
            <defs>
              <!-- 3D Gradients -->
              <linearGradient id="doc-grad" x1="8" y1="4" x2="24" y2="28" gradientUnits="userSpaceOnUse">
                <stop offset="0%" stop-color="#ffffff" />
                <stop offset="100%" stop-color="#f1f5f9" />
              </linearGradient>
              
              <linearGradient id="check-grad" x1="12" y1="18" x2="24" y2="10" gradientUnits="userSpaceOnUse">
                <stop offset="0%" stop-color="#2563eb" />
                <stop offset="100%" stop-color="#60a5fa" />
              </linearGradient>
              
              <linearGradient id="laser-grad" x1="4" y1="16" x2="28" y2="16" gradientUnits="userSpaceOnUse">
                <stop offset="0%" stop-color="#60a5fa" stop-opacity="0" />
                <stop offset="50%" stop-color="#3b82f6" stop-opacity="1" />
                <stop offset="100%" stop-color="#60a5fa" stop-opacity="0" />
              </linearGradient>

              <!-- Depth Shadows & Glows -->
              <filter id="doc-shadow" x="-20%" y="-20%" width="140%" height="140%">
                <feDropShadow dx="0" dy="2" stdDeviation="1.5" flood-color="#3b82f6" flood-opacity="0.12" />
              </filter>
              
              <filter id="check-shadow" x="-30%" y="-30%" width="160%" height="160%">
                <feDropShadow dx="0" dy="3" stdDeviation="2" flood-color="#2563eb" flood-opacity="0.3" />
              </filter>

              <filter id="laser-glow" x="-20%" y="-50%" width="140%" height="200%">
                <feGaussianBlur stdDeviation="1" result="blur" />
                <feComposite in="SourceGraphic" in2="blur" operator="over" />
              </filter>
            </defs>

            <!-- Glowing background aura -->
            <circle cx="16" cy="16" r="14" fill="#3b82f6" opacity="0.05" />

            <!-- The Exam Document Sheet -->
            <rect x="8" y="4" width="16" height="22" rx="3" fill="url(#doc-grad)" stroke="#cbd5e1" stroke-width="1.2" filter="url(#doc-shadow)" />
            
            <!-- Exam text lines -->
            <line x1="11" y1="9" x2="21" y2="9" stroke="#94a3b8" stroke-width="1.5" stroke-linecap="round" opacity="0.5" />
            <line x1="11" y1="13" x2="21" y2="13" stroke="#94a3b8" stroke-width="1.5" stroke-linecap="round" opacity="0.5" />
            <line x1="11" y1="17" x2="17" y2="17" stroke="#94a3b8" stroke-width="1.5" stroke-linecap="round" opacity="0.5" />
            <line x1="11" y1="21" x2="19" y2="21" stroke="#94a3b8" stroke-width="1.5" stroke-linecap="round" opacity="0.5" />

            <!-- Laser Scan Beam (representing automation/detection) -->
            <g class="laser-group">
              <path d="M4 15.5 H28" stroke="url(#laser-grad)" stroke-width="2" stroke-linecap="round" filter="url(#laser-glow)" />
              <circle cx="16" cy="15.5" r="1.5" fill="#3b82f6" />
            </g>

            <!-- Floating 3D Checkmark (representing successful auto-grading) -->
            <path d="M12.5 17.5L15.5 20.5L23 11" stroke="url(#check-grad)" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" filter="url(#check-shadow)" />

            <!-- Green success correction badge -->
            <circle cx="23" cy="23" r="2.5" fill="#10b981" />
            <circle cx="23" cy="23" r="1.2" fill="#ffffff" />
          </svg>
          <h1 class="login-title">تسجيل الدخول</h1>
        </div>

        <div v-if="authStore.error" class="login-error">
          {{ authStore.error }}
        </div>

        <form @submit.prevent="handleLogin" class="login-form">
          <!-- Username Input -->
          <div class="form-group">
            <div class="input-wrapper" :class="{ 'active': email.length > 0 || isEmailFocused, 'has-error': authStore.error }">
              <input
                v-model="email"
                type="text"
                class="form-input"
                :disabled="authStore.loading"
                @focus="isEmailFocused = true"
                @blur="isEmailFocused = false"
                required
                autofocus
              />
              <label class="floating-label">اسم المستخدم</label>
              <svg class="icon-right" viewBox="0 0 24 24" fill="none">
                <circle cx="12" cy="7" r="4.5" stroke="currentColor" stroke-width="2" fill="none" />
                <path d="M5 20a7 7 0 0 1 14 0H5z" stroke="currentColor" stroke-width="2" fill="none" stroke-linejoin="round" />
              </svg>
            </div>
          </div>

          <!-- Password Input -->
          <div class="form-group">
            <div class="input-wrapper" :class="{ 'active': password.length > 0 || isPasswordFocused, 'has-error': authStore.error }">
              <input
                v-model="password"
                :type="showPassword ? 'text' : 'password'"
                class="form-input password-input"
                :disabled="authStore.loading"
                @focus="isPasswordFocused = true"
                @blur="isPasswordFocused = false"
                required
              />
              <label class="floating-label">كلمة السر</label>
              <svg class="icon-right" viewBox="0 0 24 24" fill="none">
                <rect x="4" y="11" width="16" height="10" rx="2" stroke="currentColor" stroke-width="2" fill="none" />
                <path d="M8 11V7a4 4 0 0 1 8 0v4" stroke="currentColor" stroke-width="2" fill="none" stroke-linejoin="round" />
              </svg>
              <svg class="icon-left" @click="togglePassword" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path v-if="!showPassword" d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path>
                <circle v-if="!showPassword" cx="12" cy="12" r="3"></circle>
                <path v-if="showPassword" d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"></path>
                <line v-if="showPassword" x1="1" y1="1" x2="23" y2="23"></line>
              </svg>
            </div>
          </div>

          <button
            type="submit"
            class="login-button"
            :class="{ 'is-loading': authStore.loading }"
            :disabled="authStore.loading"
          >
            <template v-if="!authStore.loading">
              <span class="btn-text">تسجيل الدخول</span>
              <svg class="btn-arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                <line x1="20" y1="12" x2="4" y2="12"></line>
                <polyline points="10 18 4 12 10 6"></polyline>
              </svg>
            </template>
            <span v-else class="spinner"></span>
          </button>
        </form>

        <div class="divider"></div>

        <div class="login-footer">
          <div class="lang-switcher">
            <a href="#" class="lang-link active">العربية</a>
            <span class="lang-divider">|</span>
            <a href="#" class="lang-link">English</a>
          </div>
          <div class="copyright">
            جميع الحقوق محفوظة - نظام التصحيح 2026
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth.js'

const router = useRouter()
const authStore = useAuthStore()

const email = ref('')
const password = ref('')
const showPassword = ref(false)

const isEmailFocused = ref(false)
const isPasswordFocused = ref(false)

const shouldShake = ref(false)

// Watch for authentication error to trigger shake animation
watch(() => authStore.error, (newVal) => {
  if (newVal) {
    shouldShake.value = true
    setTimeout(() => {
      shouldShake.value = false
    }, 500)
  }
})

function togglePassword() {
  if (!authStore.loading) {
    showPassword.value = !showPassword.value
  }
}

async function handleLogin() {
  const success = await authStore.login(email.value, password.value)
  if (success) {
    router.push('/')
  }
}
</script>

<style scoped>
@import url('https://fonts.googleapis.com/css2?family=Almarai:wght@300;400;700;800&family=Cairo:wght@400;500;600;700;800&display=swap');

.login-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: radial-gradient(120% 120% at 50% 20%, #f4f7fc 0%, #dbe4f0 100%);
  font-family: 'Almarai', 'Cairo', sans-serif;
  margin: 0;
  padding: 24px;
  box-sizing: border-box;
}

.login-card {
  width: 100%;
  max-width: 660px; /* Kept the wide card size you like */
  background: #ffffff;
  border-radius: 24px;
  padding: 44px 36px 32px 36px; /* Tight side padding (36px) so fields stretch to 588px wide */
  border: 1.5px solid #2563eb;
  box-shadow: 
    0 0 0 6px #edf2f7,                      /* Gray-blue separation gap */
    0 20px 45px rgba(37, 99, 235, 0.14),    /* Highly visible blue glow/shadow */
    0 4px 15px rgba(15, 23, 42, 0.08),      /* Grounding dark shadow for 3D realism */
    inset 0 2px 4px rgba(255, 255, 255, 0.9);
  display: flex;
  flex-direction: column;
  align-items: center;
  transition: all 0.3s ease;
}

.login-card:hover {
  box-shadow: 
    0 0 0 6px #e2e8f0,
    0 25px 55px rgba(37, 99, 235, 0.18),    /* Stronger, clearer hover shadow glow */
    0 8px 25px rgba(15, 23, 42, 0.12),
    inset 0 2px 4px rgba(255, 255, 255, 0.9);
}

.login-header {
  display: flex;
  flex-direction: column;
  align-items: center;
  margin-bottom: 28px; /* Compacted to prevent empty vertical space */
}

.login-logo {
  width: 60px; /* Proportionate logo size */
  height: 60px;
  margin-bottom: 12px;
  filter: drop-shadow(0 4px 8px rgba(37, 99, 235, 0.15));
  transition: transform 0.3s cubic-bezier(0.34, 1.56, 0.64, 1);
}

.login-logo:hover {
  transform: translateY(-2px) scale(1.06);
}

.login-title {
  font-family: 'Almarai', 'Cairo', sans-serif;
  font-size: 26px;
  font-weight: 800;
  color: #2563eb;
  margin: 0;
  letter-spacing: normal;
  background: none;
  -webkit-text-fill-color: #2563eb;
}

.login-error {
  width: 100%;
  background: #fee2e2;
  color: #b91c1c;
  padding: 12px;
  border-radius: 8px;
  font-size: 14px;
  text-align: center;
  margin-bottom: 24px;
  font-weight: 500;
}

.login-form {
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: 22px; /* Unified equal spacing inside form */
}

.form-group {
  width: 100%;
}

.input-wrapper {
  position: relative;
  width: 100%;
}

.floating-label {
  position: absolute;
  right: 48px;
  top: 50%;
  transform: translateY(-50%) scale(1);
  transform-origin: right center;
  background: transparent;
  padding: 0 4px;
  color: #889fc6;
  font-size: 16px;
  font-weight: 500;
  pointer-events: none;
  transition: transform 0.2s cubic-bezier(0.4, 0, 0.2, 1), 
              color 0.2s cubic-bezier(0.4, 0, 0.2, 1), 
              background-color 0.15s ease;
  z-index: 10;
}

.form-input {
  width: 100%;
  height: 58px; /* Proportionate, tall premium input height */
  padding: 0 48px;
  border: 2px solid #d8e2ef; /* Constant 2px border width to prevent layout shifts */
  border-radius: 12px; /* Proportionate organic border radius */
  font-size: 16.5px;
  color: #1e293b;
  outline: none;
  background: #f8fafc;
  font-family: 'Almarai', 'Cairo', sans-serif;
  text-align: right;
  box-sizing: border-box;
  font-weight: 500;
  transition: border-color 0.2s cubic-bezier(0.4, 0, 0.2, 1),
              background-color 0.2s cubic-bezier(0.4, 0, 0.2, 1),
              box-shadow 0.2s cubic-bezier(0.4, 0, 0.2, 1);
}

.password-input {
  font-family: 'Courier New', Courier, monospace;
  font-size: 18px;
  letter-spacing: 2px;
}
.password-input[type="text"] {
  font-family: 'Almarai', 'Cairo', sans-serif;
  font-size: 16px;
  letter-spacing: normal;
}

.icon-right {
  position: absolute;
  right: 16px;
  top: 50%;
  transform: translateY(-50%);
  color: #889fc6;
  width: 22px;
  height: 22px;
  pointer-events: none;
  transition: color 0.2s cubic-bezier(0.4, 0, 0.2, 1);
}

.icon-left {
  position: absolute;
  left: 16px;
  top: 50%;
  transform: translateY(-50%);
  color: #889fc6;
  width: 22px;
  height: 22px;
  cursor: pointer;
  transition: color 0.2s;
}

.icon-left:hover {
  color: #2563eb;
}

/* Active State (Focused or Has Value) */
.input-wrapper.active .form-input {
  border-color: #2563eb;
  background: #ffffff;
  box-shadow: 
    inset 0 2px 4px rgba(37, 99, 235, 0.02),
    0 0 10px rgba(37, 99, 235, 0.08);
}

.form-input:focus {
  border-color: #2563eb;
  background: #ffffff;
  box-shadow: 
    inset 0 2px 4px rgba(37, 99, 235, 0.02),
    0 0 10px rgba(37, 99, 235, 0.08);
}

/* Error states for input fields */
.input-wrapper.has-error .form-input {
  border-color: #ef4444 !important;
}

.input-wrapper.has-error .floating-label {
  color: #ef4444 !important;
}

.input-wrapper.has-error .icon-right {
  color: #ef4444 !important;
}

.input-wrapper.has-error .form-input:focus {
  box-shadow: 
    inset 0 2px 4px rgba(239, 68, 68, 0.02),
    0 0 10px rgba(239, 68, 68, 0.12) !important;
}

.input-wrapper.active .floating-label {
  transform: translateY(-50%) translateY(-29px) scale(0.82); /* Offset for 58px input height */
  color: #2563eb;
  background-color: #ffffff;
  font-weight: 700;
}

.input-wrapper.active .icon-right {
  color: #2563eb;
}

.login-button {
  position: relative;
  overflow: hidden;
  width: 100%;
  height: 58px; /* Unified height matching the input fields */
  background: #2563eb; /* Pure vibrant blue */
  color: #ffffff;
  border: none;
  border-radius: 12px; /* Match inputs */
  font-size: 16.5px;
  font-weight: 700;
  font-family: 'Almarai', 'Cairo', sans-serif;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  transition: all 0.35s cubic-bezier(0.4, 0, 0.2, 1);
  margin: 0; /* Removed margin to maintain absolute equal spacing via form gaps */
  box-shadow: 
    inset 0 1px 0 0 rgba(255, 255, 255, 0.2),
    0 4px 12px rgba(37, 99, 235, 0.2);
}

.login-button::before {
  content: '';
  position: absolute;
  top: 0;
  left: -100%;
  width: 50%;
  height: 100%;
  background: linear-gradient(
    90deg,
    rgba(255, 255, 255, 0) 0%,
    rgba(255, 255, 255, 0.25) 50%,
    rgba(255, 255, 255, 0) 100%
  );
  transform: skewX(-25deg);
  transition: left 0.6s ease;
}

.login-button:hover:not(:disabled)::before {
  left: 150%;
  transition: left 0.65s cubic-bezier(0.4, 0, 0.2, 1);
}

.login-button:hover:not(:disabled) {
  background: #1d4ed8;
  box-shadow: 
    inset 0 1px 0 0 rgba(255, 255, 255, 0.2),
    0 8px 20px rgba(37, 99, 235, 0.3);
  transform: translateY(-1px);
}

.login-button.is-loading {
  width: 52px;
  border-radius: 50%;
  background: #729be3; /* Light blue as in the user's screenshot */
  padding: 0;
  cursor: default;
  pointer-events: none;
  box-shadow: 0 4px 14px rgba(114, 155, 227, 0.45);
}

.btn-arrow {
  width: 20px;
  height: 20px;
  stroke-width: 2.2px;
}

.spinner {
  width: 24px;
  height: 24px;
  border: 3px solid rgba(255, 255, 255, 0.3);
  border-top-color: #ffffff;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

.divider {
  width: 100%;
  height: 1px;
  background: #e2e8f0;
  margin: 28px 0 20px 0; /* Proportionate divider margins */
  opacity: 0.8;
}

.login-footer {
  width: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
}

.lang-switcher {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 14px;
  color: #2563eb;
  font-weight: 700;
}

.lang-link {
  position: relative;
  color: #889fc6;
  text-decoration: none;
  transition: color 0.25s ease;
  font-weight: 500;
  padding-bottom: 2px;
}

.lang-link::after {
  content: '';
  position: absolute;
  width: 100%;
  transform: scaleX(0);
  height: 2px;
  bottom: 0;
  left: 0;
  background-color: #2563eb;
  transform-origin: bottom center;
  transition: transform 0.25s ease-out;
}

.lang-link:hover::after,
.lang-link.active::after {
  transform: scaleX(1);
}

/* Hide active line when user is hovering other options in the switcher */
.lang-switcher:hover .lang-link.active::after {
  transform: scaleX(0);
}

/* Force the hovered option to display the line */
.lang-switcher:hover .lang-link:hover::after {
  transform: scaleX(1);
}

.lang-link:hover {
  color: #2563eb;
}

.lang-link.active {
  color: #2563eb;
  font-weight: 700;
}

/* Switcher hover states to slide color transition */
.lang-switcher:hover .lang-link.active {
  color: #889fc6;
  font-weight: 500;
}

.lang-switcher:hover .lang-link:hover {
  color: #2563eb;
  font-weight: 700;
}

.lang-divider {
  color: #cbd5e1;
  font-weight: 400;
}

.copyright {
  font-size: 13px;
  color: #a0aec0;
  margin-top: 4px;
  font-weight: 500;
}

/* ── iOS-like Shake Animation ── */
.card-shake-wrapper.shake-active {
  animation: shake 0.4s cubic-bezier(.36,.07,.19,.97) both;
}

@keyframes shake {
  0%, 100% { transform: translateX(0); }
  12.5%, 37.5%, 62.5%, 87.5% { transform: translateX(-8px); }
  25%, 50%, 75% { transform: translateX(8px); }
}

/* ── Smart Laser Scanning Animation ── */
.laser-group {
  animation: laser-scan 4s ease-in-out infinite alternate;
  transform-origin: center;
}

@keyframes laser-scan {
  0% {
    transform: translateY(-5px);
  }
  100% {
    transform: translateY(7px);
  }
}
</style>
