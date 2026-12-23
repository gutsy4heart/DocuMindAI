import { useCallback, useEffect, useState } from 'react'
import { api } from './api'
import { err } from './format'

export function useLoad<T>(path: string, poll = false) {
  const [data, setData] = useState<T | null>(null),
    [error, setError] = useState(''),
    [revision, bump] = useState(0)
  const refresh = useCallback(() => bump((n) => n + 1), [])
  useEffect(() => {
    let active = true
    const load = () =>
      api<T>(path)
        .then((d) => {
          if (active) {
            setData(d)
            setError('')
          }
        })
        .catch((e) => {
          if (active) setError(err(e))
        })
    void load()
    const timer = poll ? setInterval(load, 3000) : undefined
    return () => {
      active = false
      clearInterval(timer)
    }
  }, [path, poll, revision])
  return { data, error, refresh }
}
