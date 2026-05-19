import { useCallback, useEffect } from 'react'
import { useAudioCapture } from './hooks/useAudioCapture'
import { useTranslationWS } from './hooks/useTranslationWS'
import { RecordButton } from './components/RecordButton'
import { Waveform } from './components/Waveform'
import { TranscriptPanel } from './components/TranscriptPanel'
import { TranslationPanel } from './components/TranslationPanel'

const STATUS_DOT: Record<string, string> = {
  connected: 'bg-green-500',
  connecting: 'bg-yellow-500 animate-pulse',
  disconnected: 'bg-gray-500',
  error: 'bg-red-500',
}

export default function App() {
  const {
    teluguText,
    englishText,
    connectionStatus,
    startSession,
    stopSession,
    sendAudioChunk,
    errorMessage,
  } = useTranslationWS()

  const { isRecording, analyserNode, startCapture, stopCapture } = useAudioCapture()

  const handleToggle = useCallback(async () => {
    if (isRecording) {
      stopCapture()
      stopSession()
    } else {
      startSession()
      await startCapture(sendAudioChunk)
    }
  }, [isRecording, startCapture, startSession, stopCapture, stopSession, sendAudioChunk])

  // Space bar shortcut
  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if (e.code === 'Space' && e.target === document.body) {
        e.preventDefault()
        handleToggle()
      }
    }
    window.addEventListener('keydown', handler)
    return () => window.removeEventListener('keydown', handler)
  }, [handleToggle])

  const notReady = connectionStatus !== 'connected'

  return (
    <div className="min-h-screen flex flex-col p-4 md:p-8 gap-6">
      {/* Header */}
      <header className="flex items-center justify-between">
        <h1 className="text-xl font-bold tracking-tight">
          Trans<span className="text-blue-400">Ind</span>
          <span className="ml-2 text-sm font-normal text-gray-400">Telugu → English</span>
        </h1>
        <div className="flex items-center gap-2 text-xs text-gray-400">
          <span className={`w-2 h-2 rounded-full ${STATUS_DOT[connectionStatus]}`} />
          {connectionStatus}
        </div>
      </header>

      {/* Error banner */}
      {errorMessage && (
        <div className="rounded-lg bg-red-950 border border-red-800 px-4 py-3 text-sm text-red-300">
          {errorMessage}
        </div>
      )}

      {/* Controls */}
      <div className="flex flex-col items-center gap-4">
        <RecordButton
          isRecording={isRecording}
          disabled={notReady}
          onClick={handleToggle}
        />
        <Waveform analyserNode={analyserNode} isActive={isRecording} />
        <p className="text-xs text-gray-500">
          {notReady ? 'Connecting to bridge…' : isRecording ? 'Recording — press Space or click to stop' : 'Press Space or click to start'}
        </p>
      </div>

      {/* Transcript panels */}
      <div className="flex-1 grid grid-cols-1 md:grid-cols-2 gap-4 min-h-0" style={{ minHeight: '300px' }}>
        <TranscriptPanel
          text={teluguText}
          isLive={isRecording}
          label="Telugu"
          lang="te"
          accentClass="text-orange-400"
        />
        <TranslationPanel
          text={englishText}
          isLive={isRecording}
          label="English"
          lang="en"
          accentClass="text-blue-400"
        />
      </div>
    </div>
  )
}
