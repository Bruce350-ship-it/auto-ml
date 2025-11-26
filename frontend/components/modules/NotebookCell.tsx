'use client'

import { useState } from 'react'
import { NotebookCell as NotebookCellType } from '@/lib/store'
import { Play, Square, Edit3, Trash2 } from 'lucide-react'

interface NotebookCellProps {
  cell: NotebookCellType
  onExecute: (cellId: string, code: string) => void
  onUpdate: (updates: Partial<NotebookCellType>) => void
  onDelete: (id: string) => void
}

export default function NotebookCell({ cell, onExecute, onUpdate, onDelete }: NotebookCellProps) {
  const [isEditing, setIsEditing] = useState(true) // Start in edit mode
  const [content, setContent] = useState(cell.content)
  const [isExecuting, setIsExecuting] = useState(false)

  const handleExecute = () => {
    if (cell.type === 'code') {
      setIsExecuting(true)
      onExecute(cell.id, content)
      // Reset executing state after a delay
      setTimeout(() => setIsExecuting(false), 1000)
    }
  }

  const handleSave = () => {
    onUpdate({ content })
    setIsEditing(false)
  }

  const handleCancel = () => {
    setContent(cell.content)
    setIsEditing(false)
  }

  return (
    <div className="bg-white rounded-lg border border-gray-200 shadow-sm">
      <div className="flex items-center justify-between px-4 py-2 border-b border-gray-200">
        <div className="flex items-center space-x-2">
          <span className="text-xs font-medium text-gray-500 uppercase tracking-wide">
            {cell.type}
          </span>
        </div>
        <div className="flex items-center space-x-2">
          <button
            onClick={() => onDelete(cell.id)}
            className="inline-flex items-center px-2 py-1 text-xs font-medium text-red-600 bg-red-50 hover:bg-red-100 rounded"
            title="Delete cell"
          >
            <Trash2 className="h-3 w-3 mr-1" />
            Delete
          </button>
          {cell.type === 'code' && (
            <button
              onClick={handleExecute}
              disabled={isExecuting}
              className="inline-flex items-center px-2 py-1 text-xs font-medium text-gray-700 bg-gray-100 hover:bg-gray-200 rounded disabled:opacity-50"
            >
              {isExecuting ? (
                <Square className="h-3 w-3 mr-1" />
              ) : (
                <Play className="h-3 w-3 mr-1" />
              )}
              {isExecuting ? 'Running...' : 'Run'}
            </button>
          )}
          <button
            onClick={() => setIsEditing(!isEditing)}
            className="inline-flex items-center px-2 py-1 text-xs font-medium text-gray-700 bg-gray-100 hover:bg-gray-200 rounded"
          >
            <Edit3 className="h-3 w-3 mr-1" />
            {isEditing ? 'View' : 'Edit'}
          </button>
        </div>
      </div>

      <div className="p-4">
        {isEditing ? (
          <div className="space-y-3">
            <textarea
              value={content}
              onChange={(e) => setContent(e.target.value)}
              className="w-full h-32 px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 font-mono text-sm"
              placeholder={cell.type === 'code' ? '# Write your code here' : '# Markdown content'}
            />
            <div className="flex justify-end space-x-2">
              <button
                onClick={handleCancel}
                className="px-3 py-1 text-sm font-medium text-gray-700 bg-gray-100 hover:bg-gray-200 rounded"
              >
                Cancel
              </button>
              <button
                onClick={handleSave}
                className="px-3 py-1 text-sm font-medium text-white bg-blue-600 hover:bg-blue-700 rounded"
              >
                Save
              </button>
            </div>
          </div>
        ) : (
          <div className="space-y-3">
            {cell.type === 'markdown' ? (
              <div
                className="prose prose-sm max-w-none"
                dangerouslySetInnerHTML={{
                  __html: cell.result || cell.content.replace(/\n/g, '<br>')
                }}
              />
            ) : (
              <pre className="bg-gray-50 p-3 rounded text-sm font-mono overflow-x-auto">
                <code>{content}</code>
              </pre>
            )}

            {cell.result && (
              <div className="mt-4 p-3 bg-gray-50 rounded border">
                <div className="text-xs font-medium text-gray-500 mb-2">Output:</div>
                <div className="text-sm">
                  {cell.isMarkdown ? (
                    <div
                      className="prose prose-sm max-w-none"
                      dangerouslySetInnerHTML={{ __html: cell.result }}
                    />
                  ) : (
                    <pre className="whitespace-pre-wrap font-mono">{cell.result}</pre>
                  )}
                </div>
                {cell.plot_images && cell.plot_images.length > 0 && (
                  <div className="mt-3 space-y-2">
                    {cell.plot_images.map((img, index) => (
                      <img
                        key={index}
                        src={img}
                        alt={`Plot ${index + 1}`}
                        className="max-w-full h-auto rounded border"
                      />
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
