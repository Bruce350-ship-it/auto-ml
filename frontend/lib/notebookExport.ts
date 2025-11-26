import type { NotebookCell } from './store'

function buildOutputs(cell: NotebookCell) {
  const outputs: any[] = []

  if (cell.result) {
    // Add textual output as stdout stream
    outputs.push({
      output_type: 'stream',
      name: 'stdout',
      text: Array.isArray(cell.result) ? cell.result : String(cell.result)
    })
  }

  if (cell.plot_images && cell.plot_images.length > 0) {
    // Add plots as image/png display_data
    for (const dataUri of cell.plot_images) {
      // Extract base64 string from data URI (remove 'data:image/png;base64,' prefix)
      const base64Data = dataUri.includes('base64,')
        ? dataUri.split('base64,')[1]
        : dataUri

      outputs.push({
        output_type: 'display_data',
        data: {
          'image/png': base64Data,
        },
        metadata: {},
      })
    }
  }

  return outputs
}

export function buildNotebookJson(cells: NotebookCell[]) {
  const nb = {
    cells: cells.map((c) => {
      if (c.type === 'markdown' || c.isMarkdown) {
        return {
          cell_type: 'markdown',
          metadata: {},
          source: (c.content || '').split('\n').map((line) => line + '\n'),
        }
      }
      return {
        cell_type: 'code',
        execution_count: null,
        metadata: {},
        source: (c.content || '').split('\n').map((line) => line + '\n'),
        outputs: buildOutputs(c),
      }
    }),
    metadata: {
      kernelspec: {
        display_name: 'Python 3',
        language: 'python',
        name: 'python3',
      },
      language_info: {
        name: 'python',
        mimetype: 'text/x-python',
        file_extension: '.py',
      },
    },
    nbformat: 4,
    nbformat_minor: 5,
  }

  return nb
}

export function downloadIpynb(cells: NotebookCell[], defaultName = 'notebook') {
  let name = prompt('Enter notebook name', defaultName) || defaultName
  name = name.trim().replace(/\s+/g, '_')
  if (!name.toLowerCase().endsWith('.ipynb')) {
    name = `${name}.ipynb`
  }
  const nb = buildNotebookJson(cells)
  const blob = new Blob([JSON.stringify(nb, null, 2)], { type: 'application/json' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = name
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(url)
}


