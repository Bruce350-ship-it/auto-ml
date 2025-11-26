import axios from 'axios'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE || '/api'

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Notebook API
export const notebookApi = {
  upload: async (filename: string, content: string, separator: string = ',') => {
    const response = await api.post('/notebook/upload', {
      filename,
      content,
      separator
    })
    return response.data
  }
}

// AutoML API
export const automlApi = {
  upload: async (file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    
    const response = await api.post('/automl/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    })
    
    return response.data
  },
  listProcessed: async () => {
    const response = await api.get('/datasets/processed')
    return response.data
  },

  getDatasetMetadata: async (file_path: string) => {
    const response = await api.get('/datasets/metadata', { params: { file_path } })
    return response.data
  },

  listUploads: async () => {
    const response = await api.get('/uploads')
    return response.data
  },

  analyze: async (file_path: string, target_column: string) => {
    const response = await api.post('/automl/analyze', {
      file_path,
      target_column
    })
    return response.data
  },

  getArtifacts: async () => {
    const response = await api.get('/automl/artifacts')
    return response.data
  },

  getRunArtifacts: async (runId: string) => {
    const response = await api.get(`/automl/artifacts/${runId}`)
    return response.data
  },

  downloadArtifactUrl: (runId: string, filename: string) => {
    // Works with Next rewrites to backend
    const base = process.env.NEXT_PUBLIC_API_BASE || '/api'
    return `${base}/automl/artifacts/${runId}/download/${encodeURIComponent(filename)}`
  },

  exportRun: async (runId: string) => {
    const response = await api.post(`/automl/export/${runId}`)
    return response.data
  }
}

// Prediction API
export const predictionApi = {
  listAvailable: async () => {
    const response = await api.get('/predict/available')
    return response.data
  },

  reset: async () => {
    const response = await api.post('/predict/reset')
    return response.data
  },

  uploadModel: async (files: {
    model?: File
    scaler?: File
    encoder?: File
    metadata?: File
  }) => {
    const formData = new FormData()
    if (files.model) formData.append('model_file', files.model)
    if (files.scaler) formData.append('scaler_file', files.scaler)
    if (files.encoder) formData.append('encoder_file', files.encoder)
    if (files.metadata) formData.append('metadata_file', files.metadata)
    
    const response = await api.post('/predict/upload_model', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    })
    
    return response.data
  },

  useModel: async (modelName: string) => {
    const response = await api.post('/predict/use_model', {
      model_name: modelName
    })
    return response.data
  },

  useTrainedModel: async (modelName: string) => {
    const response = await api.post('/predict/use_trained', {
      model_name: modelName
    })
    return response.data
  },

  getModels: async () => {
    const response = await api.get('/predict/models')
    return response.data
  },

  getSchema: async () => {
    const response = await api.get('/predict/schema')
    return response.data
  },

  updateSchema: async (features: any[]) => {
    const response = await api.post('/predict/update_schema', {
      features
    })
    return response.data
  },

  predict: async (rows: any[]) => {
    const response = await api.post('/predict/predict', {
      rows
    })
    return response.data
  },

  getModelInfo: async () => {
    const response = await api.get('/predict/model_info')
    return response.data
  }
}

export default api

// Health API
export const systemApi = {
  health: async () => {
    // Prefer NEXT_PUBLIC_API_BASE if provided; otherwise default to localhost
    const apiBase = process.env.NEXT_PUBLIC_API_BASE || 'http://localhost:8000/api'
    const root = apiBase.replace(/\/api\/?$/, '')
    const response = await fetch(`${root}/health`, { cache: 'no-store' })
    if (!response.ok) throw new Error('Health check failed')
    return await response.json()
  }
}
