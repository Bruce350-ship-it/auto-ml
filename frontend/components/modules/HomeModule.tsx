'use client'

import { useEffect, useRef, useState } from 'react'
import { useAppStore } from '@/lib/store'
import { automlApi } from '@/lib/api'
import { systemApi } from '@/lib/api'
import { notebookWs } from '@/lib/websocket'
import { Upload, BookOpen, Brain } from 'lucide-react'

export default function HomeModule() {
  const { dataset, setDataset, setActiveModule, addLog } = useAppStore()
  const [uploads, setUploads] = useState<{ filename: string; path: string }[]>([])
  const [useExisting, setUseExisting] = useState<boolean>(true)
  const [uploading, setUploading] = useState(false)
  const fileInputRef = useRef<HTMLInputElement>(null)
  const [backendUp, setBackendUp] = useState(false)
  const [wsConnected, setWsConnected] = useState(false)

  useEffect(() => {
    let mounted = true
    const check = async () => {
      try {
        const h = await systemApi.health()
        if (mounted) setBackendUp(Boolean(h))
      } catch {
        if (mounted) setBackendUp(false)
      }
      if (mounted) setWsConnected(notebookWs.isConnected())
    }
    check()
    const t = setInterval(check, 4000)
    return () => { mounted = false; clearInterval(t) }
  }, [])

  useEffect(() => {
    ;(async () => {
      try {
        const r = await automlApi.listUploads()
        const u = (r.uploads || []).map((x: any)=>({ filename: x.filename, path: x.path }))
        setUploads(u)
        if (u.length === 0) setUseExisting(false)
      } catch {}
    })()
  }, [])

  const handlePickExisting = async (path: string) => {
    if (!path) return
    try {
      const meta = await automlApi.getDatasetMetadata(path)
      setDataset(meta)
    } catch {}
  }

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    setUploading(true)
    try {
      const resp = await automlApi.upload(file)
      setDataset(resp)
      addLog?.(`Uploaded ${resp.filename} (${resp.shape.rows} x ${resp.shape.columns})`)
    } catch (err: any) {
      addLog?.(`Upload failed: ${err?.message || err}`)
    } finally {
      setUploading(false)
    }
  }

  return (
    <div>
      <div className="bg-white shadow-sm border p-6">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-xl font-semibold text-gray-900">Home</h2>
            <p className="text-gray-600 text-sm">Backend and WebSocket status, and dataset selection</p>
          </div>
          <div className="flex items-center space-x-6">
            <div className="flex items-center space-x-2">
              <div className={`w-2 h-2 rounded-full ${backendUp ? 'bg-green-400' : 'bg-red-400'}`}></div>
              <span className="text-sm text-gray-600">Backend</span>
            </div>
            <div className="flex items-center space-x-2">
              <div className={`w-2 h-2 rounded-full ${wsConnected ? 'bg-green-400' : 'bg-yellow-400'}`}></div>
              <span className="text-sm text-gray-600">WS</span>
            </div>
          </div>
        </div>
      </div>

      <div className='p-6 space-y-6'>
      <div className="bg-white rounded-lg shadow-sm border p-6">
        <h2 className="text-xl font-semibold text-gray-900 mb-4">Choose a Dataset</h2>
        {uploads.length > 0 && (
          <div className="mb-4 text-sm">
            <label className="mr-6 inline-flex items-center gap-2">
              <input type="radio" checked={useExisting} onChange={()=>setUseExisting(true)} /> Use existing (data/uploads)
            </label>
            <label className="inline-flex items-center gap-2">
              <input type="radio" checked={!useExisting} onChange={()=>setUseExisting(false)} /> Upload new
            </label>
          </div>
        )}

        {useExisting && uploads.length > 0 ? (
          <div className="max-w-lg space-y-3">
            <label className="block text-sm font-medium text-gray-700">Existing uploads</label>
            <select className="w-full border rounded px-3 py-2" defaultValue="" onChange={e=>handlePickExisting(e.target.value)}>
              <option value="">Select a CSV</option>
              {uploads.map(u => (
                <option key={u.path} value={u.path}>{u.filename}</option>
              ))}
            </select>
          </div>
        ) : (
          <div className="flex items-center gap-3">
            <input ref={fileInputRef} type="file" accept=".csv" className="hidden" onChange={handleUpload} />
            <button onClick={()=>fileInputRef.current?.click()} disabled={uploading}
              className="inline-flex items-center px-4 py-2 border rounded-md bg-white text-sm">
              {uploading ? <span className="mr-2 animate-spin">⏳</span> : <Upload className="h-4 w-4 mr-2" />}
              {uploading ? 'Uploading...' : 'Choose CSV'}
            </button>
          </div>
        )}
      </div>

      {dataset && (
        <div className="bg-white rounded-lg shadow-sm border p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Dataset Overview</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
            <div>
              <div className="text-sm text-gray-500">Filename</div>
              <div className="text-gray-900">{dataset.filename}</div>
            </div>
            <div>
              <div className="text-sm text-gray-500">Shape</div>
              <div className="text-gray-900">{dataset.shape.rows} rows × {dataset.shape.columns} columns</div>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
            <div>
              <div className="text-sm font-medium text-gray-700 mb-2">Numeric Columns ({dataset.column_types.numeric.length})</div>
              <div className="text-sm text-gray-800 border rounded p-3 max-h-44 overflow-auto">
                {dataset.column_types.numeric.length === 0 ? '—' : dataset.column_types.numeric.join(', ')}
              </div>
            </div>
            <div>
              <div className="text-sm font-medium text-gray-700 mb-2">Categorical Columns ({dataset.column_types.categorical.length})</div>
              <div className="text-sm text-gray-800 border rounded p-3 max-h-44 overflow-auto">
                {dataset.column_types.categorical.length === 0 ? '—' : dataset.column_types.categorical.join(', ')}
              </div>
            </div>
          </div>

          <div>
            <div className="text-sm font-medium text-gray-700 mb-2">Preview</div>
            <div className="overflow-auto border rounded">
              <table className="min-w-full text-sm">
                <thead className="bg-gray-50 sticky top-0">
                  <tr>
                    {dataset.columns.map((col) => (
                      <th key={col} className="px-3 py-2 text-left font-medium text-gray-700 border-b whitespace-nowrap">{col}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {dataset.preview.slice(0, 10).map((row, idx) => (
                    <tr key={idx} className={idx % 2 === 0 ? 'bg-white' : 'bg-gray-50'}>
                      {dataset.columns.map((col) => (
                        <td key={col} className="px-3 py-2 border-b whitespace-nowrap text-gray-800">{String(row[col] ?? '')}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      <div className="bg-white rounded-lg shadow-sm border p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-3">Next</h3>
        <p className="text-sm text-gray-600 mb-4">Open your selected dataset in the Notebook for EDA or go straight to AutoML.</p>
        <div className="flex gap-3">
          <button
            onClick={()=> setActiveModule('notebook')}
            disabled={!dataset}
            className="inline-flex items-center px-4 py-2 bg-blue-600 text-white rounded-md text-sm disabled:opacity-50"
          >
            <BookOpen className="h-4 w-4 mr-2"/> Open in Notebook
          </button>
          <button
            onClick={()=> setActiveModule('automl')}
            disabled={!dataset}
            className="inline-flex items-center px-4 py-2 bg-indigo-600 text-white rounded-md text-sm disabled:opacity-50"
          >
            <Brain className="h-4 w-4 mr-2"/> Go to AutoML
          </button>
        </div>
      </div>
      </div>
    </div>
  )
}
