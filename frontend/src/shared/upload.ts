import { bytes } from './format'

export function uploadForm(file: File, maxBytes?: number) {
  if (!file.size) throw new Error('This file is empty.')
  if (maxBytes != null && file.size > maxBytes) {
    throw new Error(`File exceeds the ${bytes(maxBytes)} upload limit.`)
  }
  const form = new FormData()
  form.append('file', file)
  return form
}
