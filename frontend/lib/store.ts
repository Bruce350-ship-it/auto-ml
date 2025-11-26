import { create } from 'zustand'

export interface DatasetInfo {
  file_id: string
  filename: string
  file_path: string
  upload_time: string
  shape: {
    rows: number
    columns: number
  }
  columns: string[]
  column_types: {
    numeric: string[]
    categorical: string[]
  }
  potential_targets: string[]
  preview: Record<string, any>[]
}

export interface AnalysisResult {
  file_path: string
  target_column: string
  shape: [number, number]
  problem_type: 'classification' | 'regression'
  missing_values: Record<string, number>
  feature_types: {
    numeric: string[]
    categorical: string[]
    datetime: string[]
  }
  data_quality: {
    missing_percentage: number
    duplicate_rows: number
    duplicate_percentage: number
    total_rows: number
    total_columns: number
  }
  recommended_strategies: {
    imputation: {
      numeric: string
      categorical: string
    }
    scaling: string
    encoding: string
    models: string[]
    feature_engineering: string[]
  }
}

export interface TrainingConfig {
  imputation: {
    numeric: string
    categorical: string
  }
  scaling: string
  encoding: string
  model: string
  feature_engineering: string[]
}

export interface TrainingProgress {
  step: number
  total_steps: number
  message: string
  percentage: number
}

export interface TrainingResults {
  status: 'completed' | 'error'
  run_id?: string
  metrics?: Record<string, number>
  feature_importances?: {
    features: string[]
    importances: number[]
  }
  confusion_matrix?: number[][]
  predictions?: {
    y_test: any[]
    y_pred: any[]
    y_pred_proba?: any[]
  }
  metadata?: any
  message?: string
}

export interface NotebookCell {
  id: string
  type: 'code' | 'markdown'
  content: string
  result?: string
  plot_images?: string[]
  isMarkdown?: boolean
}

export interface PredictionModel {
  model_name: string
  model_type: string
  has_predict: boolean
  has_predict_proba: boolean
  has_scaler: boolean
  has_encoder: boolean
  feature_names?: string[]
  n_features?: number
  classes?: string[]
  n_classes?: number
}

export interface PredictionSchema {
  features: Array<{
    name: string
    type: 'numerical' | 'categorical'
    values?: string[]
  }>
  needs_manual_input: boolean
  inference_method?: string
}

export interface PredictionResult {
  predictions: any[]
  probabilities?: any[][]
  classes?: string[]
  n_samples: number
  warnings?: string[]
}

interface AppStore {
  // Active module
  activeModule: 'home' | 'notebook' | 'automl' | 'predict'
  setActiveModule: (module: 'home' | 'notebook' | 'automl' | 'predict') => void

  // Dataset state
  dataset: DatasetInfo | null
  setDataset: (dataset: DatasetInfo | null) => void

  // Analysis state
  analysis: AnalysisResult | null
  setAnalysis: (analysis: AnalysisResult | null) => void

  // Configuration state
  config: TrainingConfig | null
  setConfig: (config: TrainingConfig | null) => void

  // Training state
  isTraining: boolean
  progress: TrainingProgress | null
  logs: string[]
  results: TrainingResults | null

  setTraining: (isTraining: boolean) => void
  setProgress: (progress: TrainingProgress | null) => void
  addLog: (log: string) => void
  setResults: (results: TrainingResults | null) => void

  // Notebook state
  notebookCells: NotebookCell[]
  addNotebookCell: (cell: NotebookCell) => void
  updateNotebookCell: (id: string, updates: Partial<NotebookCell>) => void
  removeNotebookCell: (id: string) => void

  // Prediction state
  activeModel: PredictionModel | null
  predictionSchema: PredictionSchema | null
  predictionResults: PredictionResult | null

  setActiveModel: (model: PredictionModel | null) => void
  setPredictionSchema: (schema: PredictionSchema | null) => void
  setPredictionResults: (results: PredictionResult | null) => void

  // WebSocket state
  isNotebookConnected: boolean
  setNotebookConnected: (connected: boolean) => void

  // Reset function
  reset: () => void
}

export const useAppStore = create<AppStore>((set) => ({
  // Active module
  activeModule: 'home',
  setActiveModule: (module) => set({ activeModule: module }),

  // WebSocket state
  isNotebookConnected: false,
  setNotebookConnected: (connected) => set({ isNotebookConnected: connected }),

  // Dataset state
  dataset: null,
  setDataset: (dataset) => set({ dataset }),

  // Analysis state
  analysis: null,
  setAnalysis: (analysis) => set({ analysis }),

  // Configuration state
  config: null,
  setConfig: (config) => set({ config }),

  // Training state
  isTraining: false,
  progress: null,
  logs: [],
  results: null,

  setTraining: (isTraining) => set({ isTraining }),
  setProgress: (progress) => set({ progress }),
  addLog: (log) => set((state) => ({ logs: [...state.logs, log] })),
  setResults: (results) => set({ results }),

  // Notebook state
  notebookCells: [],
  addNotebookCell: (cell) => set((state) => ({
    notebookCells: [...state.notebookCells, cell]
  })),
  updateNotebookCell: (id, updates) => set((state) => ({
    notebookCells: state.notebookCells.map(cell =>
      cell.id === id ? { ...cell, ...updates } : cell
    )
  })),
  removeNotebookCell: (id) => set((state) => ({
    notebookCells: state.notebookCells.filter(cell => cell.id !== id)
  })),

  // Prediction state
  activeModel: null,
  predictionSchema: null,
  predictionResults: null,

  setActiveModel: (model) => set({ activeModel: model }),
  setPredictionSchema: (schema) => set({ predictionSchema: schema }),
  setPredictionResults: (results) => set({ predictionResults: results }),

  // Reset function
  reset: () => set({
    activeModule: 'notebook',
    isNotebookConnected: false,
    dataset: null,
    analysis: null,
    config: null,
    isTraining: false,
    progress: null,
    logs: [],
    results: null,
    notebookCells: [],
    activeModel: null,
    predictionSchema: null,
    predictionResults: null
  })
}))


