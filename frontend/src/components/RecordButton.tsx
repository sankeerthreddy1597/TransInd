interface Props {
  isRecording: boolean
  disabled: boolean
  onClick: () => void
}

export function RecordButton({ isRecording, disabled, onClick }: Props) {
  return (
    <button
      onClick={onClick}
      disabled={disabled}
      className={`
        relative flex items-center justify-center w-20 h-20 rounded-full
        font-semibold text-sm transition-all duration-200 select-none
        focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-offset-gray-950
        disabled:opacity-40 disabled:cursor-not-allowed
        ${isRecording
          ? 'bg-red-600 hover:bg-red-700 focus:ring-red-500 shadow-lg shadow-red-900/50'
          : 'bg-blue-600 hover:bg-blue-700 focus:ring-blue-500 shadow-lg shadow-blue-900/50'
        }
      `}
    >
      {isRecording && (
        <span className="absolute inset-0 rounded-full bg-red-500 opacity-40 animate-ping" />
      )}
      <span className="relative z-10">
        {isRecording ? (
          <svg className="w-8 h-8" fill="currentColor" viewBox="0 0 24 24">
            <rect x="6" y="6" width="12" height="12" rx="2" />
          </svg>
        ) : (
          <svg className="w-8 h-8" fill="currentColor" viewBox="0 0 24 24">
            <path d="M12 1a4 4 0 0 1 4 4v6a4 4 0 0 1-8 0V5a4 4 0 0 1 4-4zm0 2a2 2 0 0 0-2 2v6a2 2 0 0 0 4 0V5a2 2 0 0 0-2-2zm7 8a1 1 0 0 1 1 1 8 8 0 0 1-7 7.93V22a1 1 0 0 1-2 0v-2.07A8 8 0 0 1 4 12a1 1 0 0 1 2 0 6 6 0 0 0 12 0 1 1 0 0 1 1-1z" />
          </svg>
        )}
      </span>
    </button>
  )
}
