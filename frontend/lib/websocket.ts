import { useAppStore } from './store'

export class WebSocketService {
  private ws: WebSocket | null = null
  private url: string
  private timeoutId: NodeJS.Timeout | null = null
  private module: 'notebook' | 'automl'

  constructor(module: 'notebook' | 'automl') {
    this.module = module
    const base = process.env.NEXT_PUBLIC_WS_BASE || 'ws://localhost:8000'
    // Align with AutoML project's websocket route
    const path = module === 'automl' ? '/ws/train' : '/ws/notebook'
    this.url = `${base}${path}`
  }

  connect(config?: any) {
    // Prevent multiple connections
    if (this.ws && this.ws.readyState === WebSocket.CONNECTING) {
      console.log('WebSocket already connecting, skipping...')
      return
    }

    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      console.log('WebSocket already connected, sending config...')
      try {
        this.ws.send(JSON.stringify(config))
        console.log('Config sent successfully')
      } catch (error) {
        console.error('Error sending config:', error)
      }
      return
    }

    if (this.ws) {
      this.disconnect()
    }

    console.log('Connecting to WebSocket...', this.url)
    console.log('Config being sent:', config)

    this.ws = new WebSocket(this.url)

    this.ws.onopen = () => {
      console.log('WebSocket connected')
      // Notify UI via store
      try {
        useAppStore.getState().addLog?.('WebSocket connected')
        if (this.module === 'notebook') {
          useAppStore.getState().setNotebookConnected(true)
        }
      } catch { }
      // Clear any existing timeout
      if (this.timeoutId) {
        clearTimeout(this.timeoutId)
        this.timeoutId = null
      }

      // Send training configuration if provided
      if (config) {
        console.log('Sending config:', config)
        try {
          this.ws?.send(JSON.stringify(config))
          console.log('Config sent successfully')
        } catch (error) {
          console.error('Error sending config:', error)
        }
      }
    }

    this.ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        this.handleMessage(data)
      } catch (error) {
        console.error('Error parsing WebSocket message:', error)
      }
    }

    this.ws.onclose = () => {
      console.log('WebSocket disconnected')
      this.ws = null
      try {
        useAppStore.getState().addLog?.('WebSocket disconnected')
        if (this.module === 'notebook') {
          useAppStore.getState().setNotebookConnected(false)
        }
      } catch { }
      if (this.timeoutId) {
        clearTimeout(this.timeoutId)
        this.timeoutId = null
      }
    }

    this.ws.onerror = (error) => {
      console.error('WebSocket error:', error)
      try { useAppStore.getState().addLog?.('WebSocket error') } catch { }
      if (this.timeoutId) {
        clearTimeout(this.timeoutId)
        this.timeoutId = null
      }
    }

    // Set a timeout to prevent hanging
    this.timeoutId = setTimeout(() => {
      console.error('WebSocket connection timeout')
      this.disconnect()
    }, 30000) // 30 second timeout
  }

  private handleMessage(data: any) {
    const {
      setProgress,
      addLog,
      setResults,
      setTraining,
      updateNotebookCell,
      addNotebookCell
    } = useAppStore.getState()

    if (data.type === 'upload_success') {
      // Handle notebook upload success
      addLog('File uploaded successfully')
    } else if (data.type === 'upload_error') {
      addLog(`Upload error: ${data.error}`)
    } else if (data.type === 'code_result') {
      // Handle notebook code execution result
      updateNotebookCell(data.cellId, {
        result: data.result,
        plot_images: data.plot_images,
        isMarkdown: data.isMarkdown
      })
      // After receiving result, append a new blank code cell (only for notebook)
      if (this.module === 'notebook') {
        addNotebookCell({
          id: Date.now().toString(),
          type: 'code',
          content: ''
        })
      }
    } else if (data.type === 'code_error') {
      updateNotebookCell(data.cellId, {
        result: `Error: ${data.error}`
      })
    } else if (data.type === 'dataset_loaded') {
      // Dataset was loaded into notebook session
      console.log('✅ Dataset loaded:', data.message)
      addLog(data.message)
    } else if (data.type === 'dataset_load_error') {
      // Error loading dataset
      console.error('❌ Dataset load error:', data.error)
      addLog(`Error loading dataset: ${data.error}`)
    } else if (data.status === 'completed') {
      // Handle AutoML training completion
      setTraining(false)
      setResults(data)
      addLog('Training completed successfully!')
    } else if (data.status === 'error') {
      setTraining(false)
      setResults({ status: 'error', message: data.message })
      addLog(`Training failed: ${data.message}`)
    } else if (data.step) {
      // Progress update
      setProgress(data)
      addLog(data.message)
    }
  }

  send(message: any) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(message))
    }
  }

  disconnect() {
    if (this.timeoutId) {
      clearTimeout(this.timeoutId)
      this.timeoutId = null
    }
    if (this.ws) {
      // Only close if the WebSocket is OPEN or CLOSING
      // Don't close if it's CONNECTING (readyState 0) - this prevents React Strict Mode issues
      if (this.ws.readyState === WebSocket.OPEN || this.ws.readyState === WebSocket.CLOSING) {
        console.log('Closing WebSocket...')
        this.ws.close()
        this.ws = null  // Only null out after closing
      } else if (this.ws.readyState === WebSocket.CONNECTING) {
        console.log('WebSocket still connecting, NOT closing to preserve connection')
        // Don't close it and DON'T null it out - let it finish connecting!
        // Schedule a check later to close if needed
        setTimeout(() => {
          // Only close if it's still connecting after 1 second (something went wrong)
          if (this.ws && this.ws.readyState === WebSocket.CONNECTING) {
            console.log('WebSocket stuck in CONNECTING state, closing now')
            this.ws.close()
            this.ws = null
          }
        }, 1000)
      } else {
        // CLOSED state - just null it out
        this.ws = null
      }
    }
  }

  isConnected(): boolean {
    const connected = this.ws?.readyState === WebSocket.OPEN
    console.log(`[${this.module}] isConnected check:`, {
      connected,
      readyState: this.ws?.readyState,
      states: { CONNECTING: WebSocket.CONNECTING, OPEN: WebSocket.OPEN, CLOSING: WebSocket.CLOSING, CLOSED: WebSocket.CLOSED }
    })
    return connected
  }
}

export const notebookWs = new WebSocketService('notebook')
export const automlWs = new WebSocketService('automl')
