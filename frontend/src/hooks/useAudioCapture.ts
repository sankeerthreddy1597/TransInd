import { useCallback, useRef, useState } from 'react'
import { float32ToPcm16, arrayBufferToBase64 } from '../lib/audio'

const SAMPLE_RATE = 16000
const CHUNK_SIZE = 4096 // samples per chunk

interface UseAudioCaptureReturn {
  isRecording: boolean
  analyserNode: AnalyserNode | null
  startCapture: (onChunk: (b64: string) => void) => Promise<void>
  stopCapture: () => void
}

export function useAudioCapture(): UseAudioCaptureReturn {
  const [isRecording, setIsRecording] = useState(false)
  const [analyserNode, setAnalyserNode] = useState<AnalyserNode | null>(null)

  const ctxRef = useRef<AudioContext | null>(null)
  const streamRef = useRef<MediaStream | null>(null)
  const processorRef = useRef<ScriptProcessorNode | null>(null)

  const startCapture = useCallback(async (onChunk: (b64: string) => void) => {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
    streamRef.current = stream

    const ctx = new AudioContext({ sampleRate: SAMPLE_RATE })
    ctxRef.current = ctx

    const source = ctx.createMediaStreamSource(stream)
    const analyser = ctx.createAnalyser()
    analyser.fftSize = 256
    setAnalyserNode(analyser)

    // ScriptProcessor is deprecated but has universal support; AudioWorklet needs
    // a separate .js file which complicates the Vite setup for now.
    const processor = ctx.createScriptProcessor(CHUNK_SIZE, 1, 1)
    processorRef.current = processor

    processor.onaudioprocess = (e) => {
      const f32 = e.inputBuffer.getChannelData(0)
      const pcm16 = float32ToPcm16(f32)
      onChunk(arrayBufferToBase64(pcm16))
    }

    source.connect(analyser)
    source.connect(processor)
    processor.connect(ctx.destination)

    setIsRecording(true)
  }, [])

  const stopCapture = useCallback(() => {
    processorRef.current?.disconnect()
    processorRef.current = null

    ctxRef.current?.close()
    ctxRef.current = null

    streamRef.current?.getTracks().forEach((t) => t.stop())
    streamRef.current = null

    setAnalyserNode(null)
    setIsRecording(false)
  }, [])

  return { isRecording, analyserNode, startCapture, stopCapture }
}
