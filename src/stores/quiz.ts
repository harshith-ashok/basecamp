import { defineStore } from 'pinia'
import { ref } from 'vue'

export interface QuizQuestionDraft {
  position: number
  question: string
  answer: string
  explanation: string
}

interface AnalyzeResult {
  suggested_name: string
  suggested_subject: string
  questions: QuizQuestionDraft[]
}

export const useQuizStore = defineStore('quiz', () => {
  const analyzing = ref(false)
  const saving = ref(false)
  const error = ref<string | null>(null)
  const result = ref<AnalyzeResult | null>(null)
  const savedPath = ref<string | null>(null)

  async function analyze(text: string) {
    error.value = null
    result.value = null
    savedPath.value = null
    analyzing.value = true
    try {
      const res = await fetch('/api/quiz/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text }),
      })
      if (!res.ok) {
        const body = await res.json().catch(() => ({}))
        throw new Error(body.detail || `Analyze failed (${res.status})`)
      }
      result.value = await res.json()
    } catch (e) {
      error.value = e instanceof Error ? e.message : String(e)
    } finally {
      analyzing.value = false
    }
  }

  async function save(name: string, subject: string, questions: QuizQuestionDraft[]) {
    error.value = null
    saving.value = true
    try {
      const res = await fetch('/api/quiz/save', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name, subject, questions }),
      })
      if (!res.ok) {
        const body = await res.json().catch(() => ({}))
        throw new Error(body.detail || `Save failed (${res.status})`)
      }
      const quiz = await res.json()
      savedPath.value = quiz.vault_path
      return quiz
    } catch (e) {
      error.value = e instanceof Error ? e.message : String(e)
      return null
    } finally {
      saving.value = false
    }
  }

  return { analyzing, saving, error, result, savedPath, analyze, save }
})
