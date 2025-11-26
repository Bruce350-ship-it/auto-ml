'use client'

import { useAppStore } from '@/lib/store'
import Sidebar from '@/components/Sidebar'
import NotebookModule from '@/components/modules/NotebookModule'
import AutoMLModule from '@/components/modules/AutoMLModule'
import PredictionModule from '@/components/modules/PredictionModule'
import HomeModule from '@/components/modules/HomeModule'

export default function Dashboard() {
  const { activeModule } = useAppStore()

  const renderModule = () => {
    switch (activeModule) {
      case 'home':
        return <HomeModule />
      case 'notebook':
        return <NotebookModule />
      case 'automl':
        return <AutoMLModule />
      case 'predict':
        return <PredictionModule />
      default:
        return <HomeModule />
    }
  }

  return (
    <div className="flex h-screen bg-gray-50">
      <Sidebar />
      <main className="flex-1 overflow-auto">
        {renderModule()}
      </main>
    </div>
  )
}


