import { defineStore } from 'pinia'
import { ref } from 'vue'

function urlBase64ToUint8Array(base64: string): Uint8Array {
  const padding = '='.repeat((4 - (base64.length % 4)) % 4)
  const base64Safe = (base64 + padding).replace(/-/g, '+').replace(/_/g, '/')
  const raw = atob(base64Safe)
  return Uint8Array.from([...raw].map((c) => c.charCodeAt(0)))
}

export const useNotificationsStore = defineStore('notifications', () => {
  const permission = ref<NotificationPermission>(
    typeof Notification !== 'undefined' ? Notification.permission : 'denied',
  )
  const subscribed = ref(false)
  const error = ref<string | null>(null)
  const testResult = ref<string | null>(null)

  async function enable() {
    error.value = null
    if (!('serviceWorker' in navigator) || !('PushManager' in window)) {
      error.value = 'Push notifications are not supported in this browser.'
      return
    }
    try {
      const perm = await Notification.requestPermission()
      permission.value = perm
      if (perm !== 'granted') return

      const registration = await navigator.serviceWorker.register('/sw.js')
      const keyRes = await fetch('/api/notifications/vapid-public-key')
      const { key } = await keyRes.json()

      const subscription = await registration.pushManager.subscribe({
        userVisibleOnly: true,
        applicationServerKey: urlBase64ToUint8Array(key) as BufferSource,
      })

      const json = subscription.toJSON()
      await fetch('/api/notifications/subscribe', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ endpoint: json.endpoint, keys: json.keys }),
      })
      subscribed.value = true
    } catch (e) {
      error.value = e instanceof Error ? e.message : String(e)
    }
  }

  async function sendTest() {
    testResult.value = null
    const res = await fetch('/api/notifications/test', { method: 'POST' })
    const data = await res.json()
    testResult.value = `Sent — pushed to ${data.pushed_to_browsers}/${data.browser_subscriptions} browser subscription(s). Check your macOS notifications too.`
  }

  return { permission, subscribed, error, testResult, enable, sendTest }
})
