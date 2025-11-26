'use client'

import { useEffect, useMemo, useRef, useState } from 'react'
import { useAppStore, TrainingConfig } from '@/lib/store'
import { automlApi } from '@/lib/api'
import { automlWs } from '@/lib/websocket'
import { Upload, PlayCircle, BarChart3, Loader2, Download } from 'lucide-react'

export default function AutoMLModule() {
  const {
    dataset,
    setDataset,
    analysis,
    setAnalysis,
    config,
    setConfig,
    isTraining,
    setTraining,
    progress,
    setProgress,
    logs,
    addLog,
    results,
    setResults,
    setActiveModule,
  } = useAppStore()

  const [target, setTarget] = useState('')
  const [sourceType, setSourceType] = useState<'uploaded' | 'processed'>('uploaded')
  const [processed, setProcessed] = useState<{ filename: string; path: string }[]>([])
  const [uploads, setUploads] = useState<{ filename: string; path: string }[]>([])
  const [useExistingUpload, setUseExistingUpload] = useState<boolean>(false)
  const [uploading, setUploading] = useState(false)
  const fileInputRef = useRef<HTMLInputElement>(null)
  const [stage, setStage] = useState<'upload'|'configure'|'train'|'results'>('upload')
  const [analysisPath, setAnalysisPath] = useState<string | null>(null)
  const [selectedPath, setSelectedPath] = useState<string | null>(null)

  useEffect(() => {
    return () => automlWs.disconnect()
  }, [])

  useEffect(() => {
    // fetch processed datasets list
    (async () => {
      try {
        const r = await automlApi.listProcessed()
        setProcessed((r.processed || []).map((f: any) => ({ filename: f.filename, path: f.path })))
      } catch {}
    })()
    // fetch uploads list for first screen prompt
    ;(async () => {
      try {
        const r = await automlApi.listUploads()
        const u = (r.uploads || []).map((f: any) => ({ filename: f.filename, path: f.path }))
        setUploads(u)
        if (u.length > 0) setUseExistingUpload(true)
      } catch {}
    })()
  }, [])

  // Auto-advance stage when data is present, mirroring original app pages
  useEffect(() => {
    if (results?.status === 'completed') setStage('results')
  }, [results])

  // If dataset already exists (from Notebook), skip upload stage
  useEffect(() => {
    if (dataset && stage === 'upload') {
      setStage('configure')
      if (!target && dataset.potential_targets?.length) setTarget(dataset.potential_targets[0])
      if (!selectedPath) setSelectedPath(dataset.file_path)
    }
  }, [dataset, stage, target, selectedPath])

  // When dataset changes to a different file, clear previous analysis/config to avoid mismatch
  const prevPathRef = useRef<string | null>(null)
  useEffect(() => {
    const currentPath = dataset?.file_path || null
    if (prevPathRef.current && currentPath && prevPathRef.current !== currentPath) {
      setAnalysis(undefined as any)
      setConfig(undefined as any)
      setResults(null)
      setStage('configure')
      setAnalysisPath(null)
    }
    prevPathRef.current = currentPath
  }, [dataset?.file_path, setAnalysis, setConfig, setResults])

  const defaultConfig: TrainingConfig = useMemo(() => ({
    imputation: { numeric: 'none', categorical: 'none' },
    scaling: 'standard',
    encoding: 'onehot',
    model: analysis?.recommended_strategies.models?.[0] || 'RandomForestClassifier',
    feature_engineering: []
  }), [analysis])

  useEffect(() => {
    if (!config && analysis) setConfig(defaultConfig)
  }, [analysis, config, defaultConfig, setConfig])

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    setUploading(true)
    try {
      const resp = await automlApi.upload(file)
      setDataset(resp)
      addLog(`Uploaded ${resp.filename} (${resp.shape.rows} x ${resp.shape.columns})`)
      setStage('configure')
    } catch (err: any) {
      addLog(`Upload failed: ${err?.message || err}`)
    } finally {
      setUploading(false)
    }
  }

  const handleAnalyze = async () => {
    if (!dataset) return
    if (!target) {
      addLog('Select a target column')
      return
    }
    try {
      const path = selectedPath || dataset.file_path
      const a = await automlApi.analyze(path, target)
      setAnalysis({ ...a, target_column: target })
      setAnalysisPath(path)
      addLog('Analysis complete')
      // populate defaults similar to original
      if (!config) {
        setConfig({
          imputation: { numeric: 'none', categorical: 'none' },
          scaling: 'standard',
          encoding: 'onehot',
          model: a?.recommended_strategies?.models?.[0] || 'RandomForestClassifier',
          feature_engineering: []
        })
      }
    } catch (err: any) {
      addLog(`Analysis failed: ${err?.message || err}`)
    }
  }

  const startTraining = () => {
    if (!dataset || !analysis || !config) return
    const path = selectedPath || dataset.file_path
    if (!analysisPath || analysisPath !== path) {
      addLog('Dataset changed. Please Analyze again before training.')
      setStage('configure')
      return
    }
    setTraining(true)
    setProgress(null)
    setResults(null)
    setStage('train')

    const wsConfig = {
      file_path: path,
      target_column: analysis.target_column,
      config,
      problem_type: analysis.problem_type,
      feature_types: analysis.feature_types
    }

    automlWs.connect(wsConfig)
  }

  const exportRun = async () => {
    if (!results?.run_id) return
    try {
      const r = await automlApi.exportRun(results.run_id)
      addLog(`Exported model to ${r.model_path}`)
      setActiveModule('predict')
    } catch (e: any) {
      addLog(`Export failed: ${e?.message || e}`)
    }
  }

  // Views adapted from original project
  const ViewUpload = (
    <div className="p-6 space-y-4">
      <div className="bg-white rounded-lg shadow-sm border p-8">
        <div className="text-center mb-6">
          <h1 className="text-2xl font-bold text-gray-900 mb-2">Select a Dataset</h1>
          <p className="text-gray-600">Use an existing upload from data/uploads or upload a new CSV</p>
        </div>
        {uploads.length > 0 && (
          <div className="mb-6 text-sm flex items-center justify-center gap-6">
            <label className="inline-flex items-center gap-2">
              <input type="radio" checked={useExistingUpload} onChange={()=>setUseExistingUpload(true)} /> Use existing
            </label>
            <label className="inline-flex items-center gap-2">
              <input type="radio" checked={!useExistingUpload} onChange={()=>setUseExistingUpload(false)} /> Upload new
            </label>
          </div>
        )}
        {useExistingUpload && uploads.length > 0 ? (
          <div className="max-w-lg mx-auto space-y-3">
            <label className="block text-sm font-medium text-gray-700">Existing uploads</label>
            <select className="w-full border rounded px-3 py-2" defaultValue="" onChange={async (e)=>{
              const path = e.target.value
              if (!path) return
              try {
                const meta = await automlApi.getDatasetMetadata(path)
                setDataset(meta)
                setSelectedPath(path)
                if (!target && meta?.potential_targets?.length) setTarget(meta.potential_targets[0])
                setStage('configure')
              } catch {}
            }}>
              <option value="">Select a CSV</option>
              {uploads.map(u => (
                <option key={u.path} value={u.path}>{u.filename}</option>
              ))}
            </select>
          </div>
        ) : (
          <div className="flex justify-center">
            <input ref={fileInputRef} type="file" accept=".csv" className="hidden" onChange={handleUpload} />
            <button onClick={()=>fileInputRef.current?.click()} disabled={uploading}
              className="inline-flex items-center px-4 py-2 border rounded-md bg-white text-sm">
              {uploading ? <Loader2 className="h-4 w-4 mr-2 animate-spin"/> : <Upload className="h-4 w-4 mr-2" />}
              {uploading ? 'Uploading...' : 'Choose CSV'}
            </button>
          </div>
        )}
      </div>
    </div>
  )

  const ViewConfigure = (
    <div className="p-6 space-y-6">
      <div className="space-y-6">
        <div className="bg-white rounded-lg shadow-sm border p-6">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">Dataset Information</h2>
          {dataset ? (
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">Source</label>
                <div className="flex items-center space-x-4 text-sm">
                  <label className="inline-flex items-center space-x-1">
                    <input type="radio" checked={sourceType==='uploaded'} onChange={()=>setSourceType('uploaded')} />
                    <span>Uploaded</span>
                  </label>
                  <label className="inline-flex items-center space-x-1">
                    <input type="radio" checked={sourceType==='processed'} onChange={()=>setSourceType('processed')} />
                    <span>Processed</span>
                  </label>
                </div>
              </div>

              {sourceType==='processed' && (
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">Choose processed CSV</label>
                  <select className="w-full px-3 py-2 border rounded" defaultValue="" onChange={async (e)=>{
                    const path = e.target.value
                    if (!path) return
                    try {
                      const meta = await automlApi.getDatasetMetadata(path)
                      setDataset(meta)
                      setSelectedPath(path)
                      // prefill target if possible
                      if (meta.potential_targets?.length) setTarget(meta.potential_targets[0])
                    } catch (err) {
                      addLog('Failed to load processed dataset metadata')
                    }
                  }}>
                    <option value="" disabled>Select a file</option>
                    {processed.map(p => (
                      <option key={p.path} value={p.path}>{p.filename}</option>
                    ))}
                  </select>
                </div>
              )}

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">Target Column</label>
                <select value={target} onChange={(e)=>setTarget(e.target.value)}
                  className="w-full px-3 py-2 border rounded">
                  <option value="">Select target</option>
                  {dataset.columns.map(c => <option key={c} value={c}>{c}</option>)}
                </select>
              </div>
              <button onClick={handleAnalyze} disabled={!target}
                className="inline-flex items-center px-4 py-2 bg-blue-600 text-white rounded disabled:opacity-50">
                <BarChart3 className="h-4 w-4 mr-2"/> Analyze Dataset
              </button>
            </div>
          ) : (
            <div className="text-gray-500 text-sm">Upload a CSV to begin.</div>
          )}
        </div>
        {analysis && (
          <div className="bg-white rounded-lg shadow-sm border p-6">
            <h2 className="text-xl font-semibold text-gray-900 mb-4">Analysis Results</h2>
            <div className="space-y-2 text-sm text-gray-700">
              <div>Problem Type: <span className="font-medium capitalize">{analysis.problem_type}</span></div>
              <div>Missing Columns: {Object.keys(analysis.missing_values).length}</div>
            </div>
          </div>
        )}
      </div>
      {analysis && config && (
        <div className="bg-white rounded-lg shadow-sm border p-6">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">Model Configuration</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4 text-sm">
            <div>
              <label className="block text-gray-700 mb-2">Numeric Imputation</label>
              <select className="w-full border rounded px-2 py-1" value={config.imputation.numeric}
                onChange={(e)=>setConfig({ ...config, imputation: { ...config.imputation, numeric: e.target.value }})}>
                <option value="mean">mean</option>
                <option value="median">median</option>
                <option value="mode">mode</option>
                <option value="none">none</option>
              </select>
            </div>
            <div>
              <label className="block text-gray-700 mb-2">Categorical Imputation</label>
              <select className="w-full border rounded px-2 py-1" value={config.imputation.categorical}
                onChange={(e)=>setConfig({ ...config, imputation: { ...config.imputation, categorical: e.target.value }})}>
                <option value="most_frequent">most_frequent</option>
                <option value="constant">constant</option>
                <option value="none">none</option>
              </select>
            </div>
            <div>
              <label className="block text-gray-700 mb-2">Scaling</label>
              <select className="w-full border rounded px-2 py-1" value={config.scaling}
                onChange={(e)=>setConfig({ ...config, scaling: e.target.value })}>
                <option value="standard">standard</option>
                <option value="minmax">minmax</option>
                <option value="robust">robust</option>
                <option value="none">none</option>
              </select>
            </div>
            <div>
              <label className="block text-gray-700 mb-2">Encoding</label>
              <select className="w-full border rounded px-2 py-1" value={config.encoding}
                onChange={(e)=>setConfig({ ...config, encoding: e.target.value })}>
                <option value="onehot">onehot</option>
                <option value="label">label</option>
                <option value="ordinal">ordinal</option>
                <option value="none">none</option>
              </select>
            </div>
            <div className="md:col-span-2">
              <label className="block text-gray-700 mb-2">Model</label>
              <select className="w-full border rounded px-2 py-1" value={config.model}
                onChange={(e)=>setConfig({ ...config, model: e.target.value })}>
                {(analysis?.recommended_strategies?.models || ['RandomForestClassifier']).map(m => (
                  <option key={m} value={m}>{m}</option>
                ))}
              </select>
            </div>
          </div>
          <div className="mt-6 flex justify-end">
            <button onClick={startTraining} disabled={!config.model}
              className="inline-flex items-center px-4 py-2 bg-green-600 text-white rounded disabled:opacity-50">
              <PlayCircle className="h-4 w-4 mr-2"/> Start Training
            </button>
          </div>
        </div>
      )}
    </div>
  )

  const ViewTrain = (
    <div className="p-6">
      <div className="bg-white rounded-lg shadow-sm border p-6">
        <div className="mb-6">
          <h2 className="text-xl font-semibold text-gray-900">Training Your Model</h2>
          <p className="text-gray-600">Live progress updates</p>
        </div>
        {progress && (
          <div className="mb-6">
            <div className="flex justify-between items-center mb-2">
              <span className="text-sm font-medium text-gray-700">{progress.message}</span>
              <span className="text-sm font-medium text-gray-500">{progress.percentage}%</span>
            </div>
            <div className="w-full bg-gray-200 rounded-full h-2">
              <div className="bg-blue-600 h-2 rounded-full" style={{ width: `${progress.percentage}%` }} />
            </div>
          </div>
        )}
        <div className="bg-gray-50 rounded p-3 h-48 overflow-auto text-xs">
          {logs.map((l,i)=>(<div key={i}>{l}</div>))}
        </div>
      </div>
    </div>
  )

  const ViewResults = (
    <div className="p-6 space-y-6">
      <div className="bg-white rounded-lg shadow-sm border p-6">
        <div className="text-xl font-semibold mb-4">Results</div>
        {results ? (
          <div className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
              {Object.entries(results.metrics || {}).map(([k,v]) => (
                <div key={k} className="border rounded p-3">
                  <div className="text-xs text-gray-500">{k}</div>
                  <div className="text-lg font-semibold">{String(v)}</div>
                </div>
              ))}
            </div>

            {analysis?.problem_type === 'classification' && Array.isArray(results.confusion_matrix) && (
              <div className="bg-white rounded border p-4">
                <div className="font-medium mb-3">Confusion Matrix</div>
                <div className="overflow-x-auto">
                  <table className="min-w-full text-sm">
                    <thead>
                      <tr>
                        <th className="px-2 py-1 text-left text-gray-500">Actual \\ Predicted</th>
                        {results.confusion_matrix[0]?.map((_: any, i: number) => (
                          <th key={i} className="px-2 py-1 text-center text-gray-500">{i}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {results.confusion_matrix.map((row: any[], i: number) => (
                        <tr key={i}>
                          <td className="px-2 py-1 text-left text-gray-500">{i}</td>
                          {row.map((cell: any, j: number) => (
                            <td key={j} className="px-2 py-1 text-center border border-gray-200">{cell}</td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {results.feature_importances && results.feature_importances.features?.length > 0 && (
              <div className="bg-white rounded border p-4">
                <div className="font-medium mb-3">Feature Importance</div>
                <div className="space-y-2">
                  {(() => {
                    const feats = results.feature_importances.features as string[]
                    const imps = results.feature_importances.importances as number[]
                    const pairs = feats.map((f, i) => ({ f, v: imps[i] || 0 }))
                    const top = pairs.slice(0, 10)
                    const max = Math.max(1, ...top.map(p => p.v))
                    return top.map(({ f, v }) => (
                      <div key={f} className="flex items-center space-x-3 text-sm">
                        <div className="w-40 truncate" title={f}>{f}</div>
                        <div className="flex-1 bg-gray-100 h-3 rounded">
                          <div className="bg-blue-600 h-3 rounded" style={{ width: `${(v/max)*100}%` }}></div>
                        </div>
                        <div className="w-14 text-right tabular-nums">{(typeof v === 'number' && v.toFixed) ? v.toFixed(4) : String(v)}</div>
                      </div>
                    ))
                  })()}
                </div>
              </div>
            )}

            {analysis?.problem_type !== 'classification' && results.predictions?.y_test && results.predictions?.y_pred && (
              <div className="bg-white rounded border p-4">
                <div className="font-medium mb-3">Predictions vs Actual</div>
                {(() => {
                  const actual: number[] = results.predictions.y_test
                  const pred: number[] = results.predictions.y_pred
                  const minA = Math.min(...actual)
                  const maxA = Math.max(...actual)
                  const minP = Math.min(...pred)
                  const maxP = Math.max(...pred)
                  const minV = Math.min(minA, minP)
                  const maxV = Math.max(maxA, maxP)
                  const w = 600, h = 280, pad = 24
                  const scale = (v: number) => pad + ((v - minV) / (maxV - minV || 1)) * (w - 2*pad)
                  const points = actual.slice(0, 500).map((a, i) => ({ x: scale(a), y: h - scale(pred[i]) }))
                  return (
                    <div className="overflow-x-auto">
                      <svg width={w} height={h} className="border border-gray-200 bg-white">
                        <line x1={pad} y1={h-pad} x2={w-pad} y2={pad} stroke="#e5e7eb" />
                        {points.map((p, i) => (
                          <circle key={i} cx={p.x} cy={p.y} r={2} fill="#2563eb" />
                        ))}
                      </svg>
                    </div>
                  )
                })()}
              </div>
            )}
            <div>
              <button onClick={exportRun} className="inline-flex items-center px-3 py-2 bg-indigo-600 text-white rounded text-sm">
                <Download className="h-4 w-4 mr-2"/> Export to Prediction
              </button>
            </div>
          </div>
        ) : (
          <div className="text-gray-500">No results.</div>
        )}
      </div>
    </div>
  )

  return (
    <div className="h-full flex flex-col overflow-auto">
      <div className="bg-white border-b border-gray-200 px-6 py-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-2xl font-bold text-gray-900">AutoML</h2>
            <p className="text-gray-600">Upload, configure, train, and review results</p>
          </div>
          <div className="flex items-center space-x-3">
            {stage==='upload' && !dataset && (
              <>
                <input ref={fileInputRef} type="file" accept=".csv" className="hidden" onChange={handleUpload} />
                <button onClick={()=>fileInputRef.current?.click()} disabled={uploading}
                  className="inline-flex items-center px-3 py-2 border rounded bg-white text-sm">
                  {uploading ? <Loader2 className="h-4 w-4 mr-2 animate-spin"/> : <Upload className="h-4 w-4 mr-2" />}
                  {uploading ? 'Uploading...' : 'Upload CSV'}
                </button>
              </>
            )}
          </div>
        </div>
      </div>

      {stage==='upload' && !dataset && ViewUpload}
      {stage==='configure' && ViewConfigure}
      {stage==='train' && ViewTrain}
      {stage==='results' && ViewResults}
    </div>
  )
}


