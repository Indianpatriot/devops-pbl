import { useEffect, useState } from 'react';

/* ─── Inline styles kept minimal so every line is explainable in a viva ─── */
const styles = {
  app:    { maxWidth: 560, margin: '40px auto', fontFamily: 'sans-serif', padding: '0 16px' },
  form:   { display: 'flex', gap: 8, marginBottom: 16 },
  input:  { flex: 1, padding: 8, fontSize: 15 },
  btn:    { padding: '8px 14px', cursor: 'pointer', fontSize: 14 },
  err:    { color: 'crimson', marginBottom: 10 },
  list:   { listStyle: 'none', padding: 0 },
  item:   { display: 'flex', alignItems: 'center', gap: 8, marginBottom: 8,
            border: '1px solid #ddd', borderRadius: 4, padding: '6px 10px' },
  text:   { flex: 1, fontSize: 15 },
  editIn: { flex: 1, padding: '4px 6px', fontSize: 15 },
};

export default function App() {
  const [notes,    setNotes]    = useState([]);   // list from server
  const [newText,  setNewText]  = useState('');   // "Add" input value
  const [editId,   setEditId]   = useState(null); // which note is being edited
  const [editText, setEditText] = useState('');   // edit input value
  const [error,    setError]    = useState('');   // error message

  /* Fetch all notes using a RELATIVE URL — works through the Ingress host */
  async function loadNotes() {
    try {
      setError('');
      const res = await fetch('/api/notes');
      if (!res.ok) throw new Error(`Failed to load notes (${res.status})`);
      setNotes(await res.json());
    } catch (e) { setError(e.message); }
  }

  // Load notes once on mount
  useEffect(() => { loadNotes(); }, []);

  /* CREATE ─ POST /api/notes */
  async function handleAdd(e) {
    e.preventDefault();
    if (!newText.trim()) return;
    try {
      setError('');
      const res = await fetch('/api/notes', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: newText.trim() }),
      });
      if (!res.ok) throw new Error(`Failed to add note (${res.status})`);
      setNewText('');
      await loadNotes();
    } catch (e) { setError(e.message); }
  }

  /* UPDATE ─ PUT /api/notes/:id */
  async function handleUpdate(id) {
    if (!editText.trim()) return;
    try {
      setError('');
      const res = await fetch(`/api/notes/${id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: editText.trim() }),
      });
      if (!res.ok) throw new Error(`Failed to update note (${res.status})`);
      setEditId(null);
      setEditText('');
      await loadNotes();
    } catch (e) { setError(e.message); }
  }

  /* DELETE ─ DELETE /api/notes/:id */
  async function handleDelete(id) {
    try {
      setError('');
      const res = await fetch(`/api/notes/${id}`, { method: 'DELETE' });
      if (!res.ok) throw new Error(`Failed to delete note (${res.status})`);
      await loadNotes();
    } catch (e) { setError(e.message); }
  }

  return (
    <main style={styles.app}>
      <h1>Notes Platform</h1>

      {/* ── CREATE form ── */}
      <form onSubmit={handleAdd} style={styles.form}>
        <input
          style={styles.input}
          value={newText}
          onChange={e => setNewText(e.target.value)}
          placeholder="Write a note (e.g. Alice's note)"
        />
        <button type="submit" style={styles.btn}>Add</button>
      </form>

      {/* Error message shown when any API call fails */}
      {error && <p style={styles.err}>{error}</p>}

      {/* ── Notes list ── */}
      <ul style={styles.list}>
        {notes.map(note => (
          <li key={note.id} style={styles.item}>
            {editId === note.id ? (
              /* ── EDIT mode ── */
              <>
                <input
                  style={styles.editIn}
                  value={editText}
                  onChange={e => setEditText(e.target.value)}
                  autoFocus
                />
                {/* Save the edited text */}
                <button style={styles.btn} onClick={() => handleUpdate(note.id)}>Save</button>
                {/* Cancel without saving */}
                <button style={styles.btn} onClick={() => { setEditId(null); setEditText(''); }}>✕</button>
              </>
            ) : (
              /* ── READ mode ── */
              <>
                <span style={styles.text}>{note.text}</span>
                {/* Switch this row into edit mode */}
                <button style={styles.btn} onClick={() => { setEditId(note.id); setEditText(note.text); }}>✏️</button>
                {/* DELETE this note */}
                <button style={{ ...styles.btn, color: 'crimson' }} onClick={() => handleDelete(note.id)}>🗑️</button>
              </>
            )}
          </li>
        ))}
      </ul>
    </main>
  );
}
