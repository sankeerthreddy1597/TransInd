import { useCallback, useEffect, useRef, useState } from 'react'

const WS_URL: string = import.meta.env.VITE_BRIDGE_WS_URL ?? 'ws://localhost:8001/ws'

type ConnectionStatus = 'disconnected' | 'connecting' | 'connected' | 'error'

interface UseTranslationWSReturn {
  teluguText: string
  englishText: string
  connectionStatus: ConnectionStatus
  startSession: () => void
  stopSession: () => void
  sendAudioChunk: (b64: string) => void
  errorMessage: string | null
}

export function useTranslationWS(): UseTranslationWSReturn {
  const [teluguText, setTeluguText] = useState('')
  const [englishText, setEnglishText] = useState('')
  const [connectionStatus, setConnectionStatus] = useState<ConnectionStatus>('disconnected')
  const [errorMessage, setErrorMessage] = useState<string | null>(null)

  const wsRef = useRef<WebSocket | null>(null)
  const sessionActiveRef = useRef(false)

  useEffect(() => {
    const ws = new WebSocket(WS_URL)
    wsRef.current = ws
    setConnectionStatus('connecting')

    ws.onopen = () => setConnectionStatus('connected')
    ws.onclose = () => setConnectionStatus('disconnected')
    ws.onerror = () => setConnectionStatus('error')

    ws.onmessage = (ev) => {
      const msg = JSON.parse(ev.data)

      if (msg.type === 'transcription.delta') {
        setTeluguText((prev) => prev + msg.delta + ' ')
      } else if (msg.type === 'translation.delta') {
        setEnglishText((prev) => prev + msg.delta + ' ')
      } else if (msg.type === 'error') {
        setErrorMessage(msg.message)
      }
    }

    return () => ws.close()
  }, [])

  const startSession = useCallback(() => {
    setTeluguText('')
    setEnglishText('')
    setErrorMessage(null)
    sessionActiveRef.current = true
    wsRef.current?.send(JSON.stringify({ type: 'session.start' }))
  }, [])

  const stopSession = useCallback(() => {
    if (!sessionActiveRef.current) return
    sessionActiveRef.current = false
    wsRef.current?.send(JSON.stringify({ type: 'session.end' }))
  }, [])

  const sendAudioChunk = useCallback((b64: string) => {
    if (!sessionActiveRef.current) return
    wsRef.current?.send(JSON.stringify({ type: 'audio.chunk', data: b64 }))
  }, [])

  return {
    teluguText,
    englishText,
    connectionStatus,
    startSession,
    stopSession,
    sendAudioChunk,
    errorMessage,
  }
}
