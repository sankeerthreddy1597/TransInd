import { useEffect, useRef } from 'react'

interface Props {
  text: string
  isLive: boolean
  label: string
  lang: string
  accentClass: string
}

export function TranscriptPanel({ text, isLive, label, lang, accentClass }: Props) {
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [text])

  return (
    <div className="flex flex-col h-full min-h-0">
      <div className={`text-xs font-semibold uppercase tracking-widest mb-2 ${accentClass}`}>
        {label}
      </div>
      <div className="flex-1 overflow-y-auto rounded-xl bg-gray-900 border border-gray-800 p-4">
        {text ? (
          <p
            lang={lang}
            className={`text-base leading-relaxed whitespace-pre-wrap ${isLive ? 'cursor-blink' : ''}`}
          >
            {text}
          </p>
        ) : (
          <p className="text-gray-600 italic text-sm">Waiting for speech…</p>
        )}
        <div ref={bottomRef} />
      </div>
    </div>
  )
}
