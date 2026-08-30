// Basecamp push-notification service worker (Phase 8).
// Deliberately minimal: show whatever the backend sent, nothing more.

self.addEventListener('push', (event) => {
  let data = { title: 'Basecamp', body: '' }
  try {
    data = event.data.json()
  } catch {
    data.body = event.data ? event.data.text() : ''
  }
  event.waitUntil(self.registration.showNotification(data.title || 'Basecamp', { body: data.body || '' }))
})

self.addEventListener('notificationclick', (event) => {
  event.notification.close()
  event.waitUntil(self.clients.openWindow('/'))
})
