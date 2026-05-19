import { useEffect, useRef } from 'react'

interface Props {
  analyserNode: AnalyserNode | null
  isActive: boolean
}

const BAR_COUNT = 40
const BAR_COLOR_ACTIVE = '#3b82f6'
const BAR_COLOR_IDLE = '#374151'

export function Waveform({ analyserNode, isActive }: Props) {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const rafRef = useRef<number | null>(null)

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')!

    const draw = () => {
      rafRef.current = requestAnimationFrame(draw)
      const { width, height } = canvas
      ctx.clearRect(0, 0, width, height)

      if (!analyserNode || !isActive) {
        const barW = (width / BAR_COUNT) * 0.6
        const gap = (width / BAR_COUNT) * 0.4
        for (let i = 0; i < BAR_COUNT; i++) {
          ctx.fillStyle = BAR_COLOR_IDLE
          ctx.fillRect(i * (barW + gap), height / 2 - 2, barW, 4)
        }
        return
      }

      const dataArray = new Uint8Array(analyserNode.frequencyBinCount)
      analyserNode.getByteFrequencyData(dataArray)

      const step = Math.floor(dataArray.length / BAR_COUNT)
      const barW = (width / BAR_COUNT) * 0.6
      const gap = (width / BAR_COUNT) * 0.4

      for (let i = 0; i < BAR_COUNT; i++) {
        const value = dataArray[i * step] / 255
        const barH = Math.max(4, value * height)
        ctx.fillStyle = BAR_COLOR_ACTIVE
        ctx.fillRect(i * (barW + gap), (height - barH) / 2, barW, barH)
      }
    }

    draw()
    return () => {
      if (rafRef.current !== null) cancelAnimationFrame(rafRef.current)
    }
  }, [analyserNode, isActive])

  return (
    <canvas
      ref={canvasRef}
      width={320}
      height={64}
      className="w-full h-16 rounded-lg bg-gray-900"
    />
  )
}
