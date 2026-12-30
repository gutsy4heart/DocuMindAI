import { ArrowUpRight, FileText } from 'lucide-react'
import type { Doc } from '../shared/api'
import { bytes, date } from '../shared/format'
import { Status } from './common'

export function DocumentTable({ documents, open }: { documents: Doc[]; open: (doc: Doc) => void }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Document name</th>
            <th>Status</th>
            <th>Size</th>
            <th>Added</th>
            <th>
              <span className="sr-only">Open</span>
            </th>
          </tr>
        </thead>
        <tbody>
          {documents.map((doc) => (
            <tr key={doc.id}>
              <td>
                <button className="document-name" onClick={() => open(doc)}>
                  <span
                    className={
                      'file-icon ' + (doc.latest_version?.filename.endsWith('.pdf') ? 'pdf' : '')
                    }
                  >
                    <FileText size={20} />
                  </span>
                  <span>
                    <strong>{doc.title}</strong>
                    <small>
                      {doc.latest_version?.filename.split('.').pop()?.toUpperCase()}
                      <span>·</span>Version {doc.latest_version?.number}{doc.restricted && ' · Restricted'}
                    </small>
                  </span>
                </button>
              </td>
              <td>
                <Status value={doc.latest_version?.status || 'UPLOADED'} />
              </td>
              <td className="muted">{bytes(doc.latest_version?.size || 0)}</td>
              <td className="muted">{date(doc.created_at)}</td>
              <td>
                <button
                  className="icon-button"
                  aria-label={'Open ' + doc.title}
                  onClick={() => open(doc)}
                >
                  <ArrowUpRight size={18} />
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
