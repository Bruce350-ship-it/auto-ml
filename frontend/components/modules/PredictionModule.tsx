'use client'

import { useEffect, useState } from 'react'
import { useAppStore } from '@/lib/store'
import { predictionApi } from '@/lib/api'
import { Upload, Play, Loader2 } from 'lucide-react'

export default function PredictionModule() {
  const {
    setActiveModel,
    activeModel,
    predictionSchema,
    setPredictionSchema,
    predictionResults,
    setPredictionResults,
  } = useAppStore()

  const [files, setFiles] = useState<{ model?: File; scaler?: File; encoder?: File; metadata?: File }>({})
  const [loading, setLoading] = useState(false)
  const [rows, setRows] = useState<any[]>([{ }])
  const [available, setAvailable] = useState<{ models: string[]; scalers: string[]; encoders: string[] }>({ models: [], scalers: [], encoders: [] })
  const [selected, setSelected] = useState<{ model?: string; scaler?: string; encoder?: string }>({})
  const [error, setError] = useState<string | null>(null)

  const fetchSchema = async () => {
    try {
      const s = await predictionApi.getSchema()
      setPredictionSchema(s)
    } catch (e) {
      // ignore if no model
    }
  }

  useEffect(() => {
    fetchSchema()
    ;(async () => {
      try {
        const a = await predictionApi.listAvailable()
        setAvailable(a)
      } catch {}
    })()
  }, [])

  const uploadAll = async () => {
    setLoading(true)
    setError(null)
    try {
      const r = await predictionApi.uploadModel(files)
      if (r.active_model) {
        const name = typeof r.active_model === 'string' ? r.active_model : (r.active_model.model_name || 'model')
        setActiveModel({
          model_name: name,
          model_type: (r.active_model.model_type || 'Unknown'),
          has_predict: true,
          has_predict_proba: true,
          has_scaler: r.active_model.has_scaler ?? false,
          has_encoder: r.active_model.has_encoder ?? false,
          feature_names: r.features || [],
        } as any)
      }
      await fetchSchema()
    } catch (e: any) {
      setError(e?.response?.data?.detail || e?.message || 'Upload failed')
    } finally {
      setLoading(false)
    }
  }

  const useSelected = async () => {
    if (!selected.model) return
    setLoading(true)
    setError(null)
    try {
      const r = await predictionApi.useModel(selected.model)
      setActiveModel({
        model_name: selected.model,
        model_type: 'Unknown',
        has_predict: true,
        has_predict_proba: true,
        has_scaler: false,
        has_encoder: false,
        feature_names: r.features || [],
      } as any)
      await fetchSchema()
    } catch (e: any) {
      setError(e?.response?.data?.detail || e?.message || 'Failed to load model')
    } finally {
      setLoading(false)
    }
  }

  const addRow = () => setRows((r) => [...r, {}])
  const removeRow = (idx: number) => setRows((r) => r.filter((_, i) => i !== idx))

  const updateCell = (idx: number, name: string, value: string) => {
    setRows((r) => r.map((row, i) => i === idx ? { ...row, [name]: value } : row))
  }

  const predict = async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await predictionApi.predict(rows)
      setPredictionResults(res)
      // Optionally refresh schema/model info after prediction
    } catch (e) {
      const anyErr: any = e as any
      const detail = anyErr?.response?.data?.detail || anyErr?.response?.data?.error || anyErr?.message || 'Prediction failed'
      setError(detail)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="h-full flex flex-col">
      <div className="bg-white border-b border-gray-200 px-6 py-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-2xl font-bold text-gray-900">Prediction</h2>
            <p className="text-gray-600">Upload a model or use exported one to make predictions</p>
          </div>
        </div>
      </div>

      <div className="p-6 space-y-6 overflow-auto">
        {/* Model Selection Section */}
        <div className="bg-white border rounded-lg p-6 shadow-sm">
          <h3 className="text-lg font-semibold mb-4">Model Selection</h3>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Select Exported Model */}
            <div className="space-y-4">
              <div>
                <h4 className="font-medium text-gray-900 mb-3">Select Exported Model</h4>
                <div className="space-y-3">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Model</label>
                    <select 
                      className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500" 
                      value={selected.model || ''} 
                      onChange={(e) => setSelected(s => ({ ...s, model: e.target.value }))}
                    >
                      <option value="">Select a model</option>
                      {available.models.map(m => <option key={m} value={m}>{m}</option>)}
                    </select>
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Scaler (optional)</label>
                    <select 
                      className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500" 
                      value={selected.scaler || ''} 
                      onChange={(e) => setSelected(s => ({ ...s, scaler: e.target.value }))}
                    >
                      <option value="">None</option>
                      {available.scalers.map(m => <option key={m} value={m}>{m}</option>)}
                    </select>
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Encoder (optional)</label>
                    <select 
                      className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500" 
                      value={selected.encoder || ''} 
                      onChange={(e) => setSelected(s => ({ ...s, encoder: e.target.value }))}
                    >
                      <option value="">None</option>
                      {available.encoders.map(m => <option key={m} value={m}>{m}</option>)}
                    </select>
                  </div>
                  <div className="flex space-x-3">
                    <button 
                      onClick={useSelected} 
                      disabled={loading || !selected.model} 
                      className="inline-flex items-center px-4 py-2 bg-indigo-600 text-white rounded-md text-sm font-medium hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed"
                    >
                      {loading ? <Loader2 className="h-4 w-4 mr-2 animate-spin"/> : <Play className="h-4 w-4 mr-2"/>}
                      Use Selected
                    </button>
                    <button 
                      onClick={async () => { const a = await predictionApi.listAvailable(); setAvailable(a) }} 
                      className="inline-flex items-center px-4 py-2 border border-gray-300 text-gray-700 rounded-md text-sm font-medium hover:bg-gray-50"
                    >
                      Refresh
                    </button>
                  </div>
                </div>
              </div>
            </div>

            {/* Upload Model */}
            <div className="space-y-4">
              <div>
                <h4 className="font-medium text-gray-900 mb-3">Or Upload Model</h4>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Model (.pkl/.joblib/.lgb)</label>
                    <input 
                      type="file" 
                      accept=".pkl,.joblib,.lgb" 
                      onChange={(e) => setFiles({ ...files, model: e.target.files?.[0] || undefined })} 
                      className="w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-md file:border-0 file:text-sm file:font-medium file:bg-indigo-50 file:text-indigo-700 hover:file:bg-indigo-100"
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Scaler (optional)</label>
                    <input 
                      type="file" 
                      accept=".pkl,.joblib" 
                      onChange={(e) => setFiles({ ...files, scaler: e.target.files?.[0] || undefined })} 
                      className="w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-md file:border-0 file:text-sm file:font-medium file:bg-gray-50 file:text-gray-700 hover:file:bg-gray-100"
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Encoder (optional)</label>
                    <input 
                      type="file" 
                      accept=".pkl,.joblib" 
                      onChange={(e) => setFiles({ ...files, encoder: e.target.files?.[0] || undefined })} 
                      className="w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-md file:border-0 file:text-sm file:font-medium file:bg-gray-50 file:text-gray-700 hover:file:bg-gray-100"
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Metadata (optional)</label>
                    <input 
                      type="file" 
                      accept=".csv,.json" 
                      onChange={(e) => setFiles({ ...files, metadata: e.target.files?.[0] || undefined })} 
                      className="w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-md file:border-0 file:text-sm file:font-medium file:bg-gray-50 file:text-gray-700 hover:file:bg-gray-100"
                    />
                  </div>
                </div>
                <button 
                  onClick={uploadAll} 
                  disabled={loading || !files.model} 
                  className="mt-3 inline-flex items-center px-4 py-2 bg-blue-600 text-white rounded-md text-sm font-medium hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {loading ? <Loader2 className="h-4 w-4 mr-2 animate-spin"/> : <Upload className="h-4 w-4 mr-2"/>}
                  {loading ? 'Uploading...' : 'Upload'}
                </button>
              </div>
            </div>
          </div>
          
          {error && (
            <div className="mt-4 text-sm text-red-600 bg-red-50 border border-red-200 rounded-md px-3 py-2">
              {error}
            </div>
          )}
        </div>

        {/* Schema Section */}
        <div className="bg-white border rounded-lg p-6 shadow-sm">
          <h3 className="text-lg font-semibold mb-4">Feature Schema</h3>
          {predictionSchema ? (
            <div className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3">
                {predictionSchema.features.map((f) => (
                  <div key={f.name} className="bg-gray-50 rounded-lg px-3 py-2 flex justify-between items-center">
                    <span className="text-sm text-gray-700 font-medium truncate" title={f.name}>{f.name}</span>
                    <span className="text-xs text-gray-500 bg-gray-200 px-2 py-1 rounded-full">{f.type}</span>
                  </div>
                ))}
              </div>
              {predictionSchema.needs_manual_input && (
                <div className="text-sm text-yellow-700 bg-yellow-50 border border-yellow-200 rounded-md px-3 py-2">
                  Schema needs manual input. Provide metadata file or update schema via API.
                </div>
              )}
            </div>
          ) : (
            <div className="text-sm text-gray-500">No schema available yet. Please select or upload a model.</div>
          )}
        </div>

        {/* Input Data Section */}
        <div className="bg-white border rounded-lg p-6 shadow-sm">
          <div className="flex justify-between items-center mb-4">
            <h3 className="text-lg font-semibold">Input Data</h3>
            <div className="flex space-x-2">
              <button 
                onClick={() => setRows((r) => [...r, {}])} 
                className="inline-flex items-center px-3 py-2 border border-gray-300 text-gray-700 rounded-md text-sm font-medium hover:bg-gray-50"
              >
                Add Row
              </button>
              <button 
                onClick={predict} 
                disabled={loading || rows.length === 0} 
                className="inline-flex items-center px-4 py-2 bg-green-600 text-white rounded-md text-sm font-medium hover:bg-green-700 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {loading ? <Loader2 className="h-4 w-4 mr-2 animate-spin"/> : <Play className="h-4 w-4 mr-2"/>}
                Predict
              </button>
              <button
                onClick={async () => {
                  try { await predictionApi.reset() } catch {}
                  setActiveModel(null as any)
                  setPredictionSchema(null as any)
                  setPredictionResults(null as any)
                  setRows([{}])
                  setSelected({})
                  setError(null)
                }}
                className="inline-flex items-center px-3 py-2 border border-gray-300 text-gray-700 rounded-md text-sm font-medium hover:bg-gray-50"
              >
                Reset
              </button>
            </div>
          </div>
          
          {predictionSchema ? (
            <div className="space-y-4">
              {rows.map((row, idx) => (
                <div key={idx} className="border border-gray-200 rounded-lg p-4">
                  <div className="flex justify-between items-center mb-3">
                    <span className="text-sm font-medium text-gray-700">Row {idx + 1}</span>
                    <button 
                      onClick={() => removeRow(idx)} 
                      className="text-xs text-red-600 hover:text-red-800"
                    >
                      Remove
                    </button>
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3">
                    {predictionSchema.features.map((f) => (
                      <div key={f.name}>
                        <label className="block text-xs font-medium text-gray-600 mb-1">{f.name}</label>
                        <input
                          placeholder={`Enter ${f.name}`}
                          className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                          value={row[f.name] ?? ''}
                          onChange={(e) => updateCell(idx, f.name, e.target.value)}
                        />
                      </div>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-sm text-gray-500">Please select or upload a model to see input fields.</div>
          )}
        </div>

        {/* Results Section */}
        <div className="bg-white border rounded-lg p-6 shadow-sm">
          <h3 className="text-lg font-semibold mb-4">Prediction Results</h3>
          {error && (
            <div className="mb-3 text-sm text-red-700 bg-red-50 border border-red-200 rounded-md px-3 py-2">
              {error}
            </div>
          )}
          {predictionResults ? (
            <div className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
                {predictionResults.predictions.map((p, i) => (
                  <div key={i} className="bg-green-50 border border-green-200 rounded-lg px-4 py-3">
                    <div className="text-sm font-medium text-green-800">Row {i + 1}</div>
                    <div className="text-lg font-semibold text-green-900">{String(p)}</div>
                  </div>
                ))}
              </div>
              {predictionResults.probabilities && (
                <div className="text-sm text-gray-600 bg-blue-50 border border-blue-200 rounded-md px-3 py-2">
                  Probabilities returned for this prediction.
                </div>
              )}
              {predictionResults.warnings && predictionResults.warnings.length > 0 && (
                <div className="text-sm text-yellow-700 bg-yellow-50 border border-yellow-200 rounded-md px-3 py-2">
                  <strong>Warnings:</strong> {predictionResults.warnings.join(' | ')}
                </div>
              )}
            </div>
          ) : (
            <div className="text-sm text-gray-500">No predictions yet. Fill in the input data and click Predict.</div>
          )}
        </div>
      </div>
    </div>
  )
}


