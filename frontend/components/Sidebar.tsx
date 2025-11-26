'use client'

import { useAppStore } from '@/lib/store'
import { 
  Home as HomeIcon,
  BookOpen, 
  Brain, 
  Zap, 
  BarChart3,
  Database,
  Settings
} from 'lucide-react'

const sidebarItems = [
  {
    id: 'home',
    label: 'Home',
    icon: HomeIcon,
    description: 'Datasets'
  },
  {
    id: 'notebook',
    label: 'Notebook',
    icon: BookOpen,
    description: 'Interactive EDA'
  },
  {
    id: 'automl',
    label: 'AutoML',
    icon: Brain,
    description: 'Model Training'
  },
  {
    id: 'predict',
    label: 'Prediction',
    icon: Zap,
    description: 'Model Serving'
  }
]

export default function Sidebar() {
  const { activeModule, setActiveModule, dataset, activeModel } = useAppStore()

  return (
    <div className="w-64 bg-white shadow-lg border-r border-gray-200">
      <div className="p-6">
        <div className="flex items-center space-x-2 mb-8">
          <BarChart3 className="h-8 w-8 text-blue-600" />
          <h1 className="text-xl font-bold text-gray-900">ML Platform</h1>
        </div>
        
        <nav className="space-y-2">
          {sidebarItems.map((item) => {
            const Icon = item.icon
            const isActive = activeModule === item.id
            const isDisabled = 
              (item.id === 'automl' && !dataset) ||
              (item.id === 'predict' && !activeModel)
            
            return (
              <button
                key={item.id}
                onClick={() => !isDisabled && setActiveModule(item.id as any)}
                disabled={isDisabled}
                className={`w-full flex items-center space-x-3 px-4 py-3 rounded-lg text-left transition-colors ${
                  isActive
                    ? 'bg-blue-50 text-blue-700 border border-blue-200'
                    : isDisabled
                    ? 'text-gray-400 cursor-not-allowed'
                    : 'text-gray-700 hover:bg-gray-50'
                }`}
              >
                <Icon className="h-5 w-5" />
                <div>
                  <div className="font-medium">{item.label}</div>
                  <div className="text-sm text-gray-500">{item.description}</div>
                </div>
              </button>
            )
          })}
        </nav>
        
        <div className="mt-8 pt-6 border-t border-gray-200">
          <div className="space-y-3">
            <div className="flex items-center space-x-2 text-sm text-gray-600">
              <Database className="h-4 w-4" />
              <span>Dataset: {dataset ? dataset.filename : 'None'}</span>
            </div>
            <div className="flex items-center space-x-2 text-sm text-gray-600">
              <Zap className="h-4 w-4" />
              <span>Model: {activeModel ? activeModel.model_name : 'None'}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}


