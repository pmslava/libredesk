import path from 'path'

// Resolves 'date-fns' to shared-ui/utils/deskTime.js in the app's own files; packages and deskTime.js itself get the real one.
export const deskTime = (root) => {
  const shim = path.resolve(root, 'shared-ui/utils/deskTime.js')
  return {
    name: 'desk-time',
    enforce: 'pre',
    resolveId: (source, importer) => {
      const from = importer?.split('?')[0]
      if (source === 'date-fns' && from && from !== shim && !from.includes('/node_modules/')) return shim
    }
  }
}
