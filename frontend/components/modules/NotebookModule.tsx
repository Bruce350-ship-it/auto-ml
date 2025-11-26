'use client'

import { useState, useRef, useEffect } from 'react'
import { useAppStore } from '@/lib/store'
import { notebookWs } from '@/lib/websocket'
import { Play, Plus, Download, BookOpen } from 'lucide-react'
import NotebookCell from './NotebookCell'
import { downloadIpynb } from '@/lib/notebookExport'

export default function NotebookModule() {
  const {
    notebookCells,
    addNotebookCell,
    updateNotebookCell,
    dataset,
    setDataset,
    isNotebookConnected
  } = useAppStore()

  const fileInputRef = useRef<HTMLInputElement>(null)

  // Connect WebSocket on mount
  useEffect(() => {
    console.log('Connecting notebook WebSocket...')
    notebookWs.connect()

    let disconnectTimeout: NodeJS.Timeout | null = null

    // Cleanup function - but with a delay to handle React Strict Mode
    return () => {
      console.log('Disconnecting notebook WebSocket...')
      // Cancel any pending disconnect
      if (disconnectTimeout) {
        clearTimeout(disconnectTimeout)
      }
      // Wait a bit before disconnecting to avoid race condition with React Strict Mode
      // In strict mode, React mounts, unmounts, then remounts
      // We don't want to close the connection during this cycle
      disconnectTimeout = setTimeout(() => {
        notebookWs.disconnect()
      }, 100)
    }
  }, [])

  // Load dataset into notebook session when dataset changes OR connection is established
  useEffect(() => {
    if (dataset && dataset.file_path && isNotebookConnected) {
      console.log('Loading dataset into notebook session:', dataset.file_path)
      notebookWs.send({
        type: 'load_dataset',
        file_path: dataset.file_path
      })
    }
  }, [dataset, isNotebookConnected])

  const addNewCell = (type: 'code' | 'markdown') => {
    const id = Date.now().toString()
    addNotebookCell({
      id,
      type,
      content: type === 'code' ? '# Write your code here' : '# Markdown cell'
    })
  }

  const executeCell = (cellId: string, code: string) => {
    console.log('executeCell called:', { cellId, code: code.substring(0, 50), connected: notebookWs.isConnected() })

    if (notebookWs.isConnected()) {
      // Send message in format backend expects: { cellId, code }
      const message = {
        cellId,
        code
      }
      console.log('Sending message to WebSocket:', message)
      notebookWs.send(message)
    } else {
      console.error('WebSocket not connected, cannot execute cell')
    }
  }

  return (
    <div className="h-full flex flex-col">
      {/* Header */}
      <div className="bg-white border-b border-gray-200 px-6 py-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-2xl font-bold text-gray-900">Interactive Notebook</h2>
            <p className="text-gray-600">Explore your data with interactive code cells</p>
          </div>
          <div className="flex items-center space-x-3">
            <button
              onClick={() => downloadIpynb(notebookCells)}
              className="inline-flex items-center px-4 py-2 border border-gray-300 rounded-md shadow-sm text-sm font-medium text-gray-700 bg-white hover:bg-gray-50"
            >
              Export .ipynb
            </button>
          </div>
        </div>
      </div>

      {/* Notebook Content */}
      <div className="flex-1 overflow-auto p-6">
        {notebookCells.length === 0 ? (
          <div className="text-center py-12">
            <BookOpen className="mx-auto h-12 w-12 text-gray-400" />
            <h3 className="mt-2 text-sm font-medium text-gray-900">No cells yet</h3>
            <p className="mt-1 text-sm text-gray-500">
              Upload a CSV file or add a new cell to get started.
            </p>
            <div className="mt-6 flex justify-center space-x-3">
              <button
                onClick={() => addNewCell('code')}
                className="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md shadow-sm text-white bg-blue-600 hover:bg-blue-700"
              >
                <Plus className="h-4 w-4 mr-2" />
                Add Code Cell
              </button>
              <button
                onClick={() => addNewCell('markdown')}
                className="inline-flex items-center px-4 py-2 border border-gray-300 text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50"
              >
                <Plus className="h-4 w-4 mr-2" />
                Add Markdown Cell
              </button>
            </div>
          </div>
        ) : (
          <div className="space-y-4">
            {notebookCells.map((cell) => (
              <NotebookCell
                key={cell.id}
                cell={cell}
                onExecute={executeCell}
                onUpdate={(updates) => updateNotebookCell(cell.id, updates)}
                onDelete={(id) => {
                  // remove from store
                  useAppStore.getState().removeNotebookCell(id)
                }}
              />
            ))}

            <div className="flex justify-center space-x-3 pt-4">
              <button
                onClick={() => addNewCell('code')}
                className="inline-flex items-center px-3 py-2 border border-gray-300 text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50"
              >
                <Plus className="h-4 w-4 mr-2" />
                Code Cell
              </button>
              <button
                onClick={() => addNewCell('markdown')}
                className="inline-flex items-center px-3 py-2 border border-gray-300 text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50"
              >
                <Plus className="h-4 w-4 mr-2" />
                Markdown Cell
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
