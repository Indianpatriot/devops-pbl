import { useEffect, useState } from 'react';

export default function App() {
  // Store the list of notes returned by the backend
  const [notes, setNotes] = useState([]);
  // Store the current text in the input box
  const [text, setText] = useState('');
  // Store any error message if an API call fails
  const [error, setError] = useState('');

  // Load existing notes from the backend using a relative URL (/api/notes)
  // Relative URLs ensure the browser sends requests through the same Ingress host
  async function loadNotes() {
    try {
      setError('');
      const res = await fetch('/api/notes');
      if (!res.ok) {
        throw new Error(`Failed to load notes (${res.status})`);
      }
      const data = await res.json();
      setNotes(data);
    } catch (err) {
      setError(err.message || 'Could not load notes.');
    }
  }

  // Fetch notes once when the page first loads
  useEffect(() => {
    loadNotes();
  }, []);

  // Send a new note to POST /api/notes and refresh the list
  async function handleAddNote(e) {
    e.preventDefault();
    if (!text.trim()) return;

    try {
      setError('');
      const res = await fetch('/api/notes', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: text.trim() }),
      });
      if (!res.ok) {
        throw new Error(`Failed to add note (${res.status})`);
      }
      setText('');
      await loadNotes();
    } catch (err) {
      setError(err.message || 'Could not add note.');
    }
  }

  return (
    <main style={{ maxWidth: 520, margin: '40px auto', fontFamily: 'sans-serif', padding: '0 16px' }}>
      <h1>Notes Platform</h1>

      {/* Form to submit a new note */}
      <form onSubmit={handleAddNote} style={{ display: 'flex', gap: 8, marginBottom: 16 }}>
        <input
          type="text"
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Write a note (e.g. Alice's note)"
          style={{ flex: 1, padding: 8 }}
        />
        <button type="submit" style={{ padding: '8px 16px' }}>
          Add
        </button>
      </form>

      {/* Show a simple error message if any API request fails */}
      {error && <p style={{ color: 'crimson' }}>{error}</p>}

      {/* Render the list of notes */}
      <ul>
        {notes.map((note) => (
          <li key={note.id} style={{ marginBottom: 6 }}>
            {note.text}
          </li>
        ))}
      </ul>
    </main>
  );
}

