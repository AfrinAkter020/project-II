import React, { useEffect, useState } from 'react';

const API_BASE_URL = 'http://localhost:8000/api';

const Highlights = () => {
  const [highlights, setHighlights] = useState([]);
  const [pastEvents, setPastEvents] = useState([]);
  const [eventId, setEventId] = useState('');
  const [caption, setCaption] = useState('');
  const [image, setImage] = useState(null);
  const [preview, setPreview] = useState('');
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const currentUser = JSON.parse(localStorage.getItem('user') || 'null');

  useEffect(() => {
    Promise.all([
      fetch(`${API_BASE_URL}/highlights/`, { credentials: 'include' }),
      fetch(`${API_BASE_URL}/events/`, { credentials: 'include' }),
    ])
      .then(async ([highlightResponse, eventResponse]) => {
        const [highlightData, eventData] = await Promise.all([
          highlightResponse.json(),
          eventResponse.json(),
        ]);
        if (!highlightResponse.ok) throw new Error(highlightData.detail || 'Could not load highlights.');
        if (!eventResponse.ok) throw new Error(eventData.detail || 'Could not load past events.');
        setHighlights(highlightData);
        setPastEvents(eventData.filter((event) => event.is_past));
      })
      .catch((requestError) => setError(requestError.message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!image) {
      setPreview('');
      return undefined;
    }
    const url = URL.createObjectURL(image);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [image]);

  const getCsrfToken = async () => {
    const response = await fetch(`${API_BASE_URL}/csrf-token/`, { credentials: 'include' });
    const data = await response.json();
    return data.csrfToken;
  };

  const submitHighlight = async (submitEvent) => {
    submitEvent.preventDefault();
    if (!image) {
      setError('Please choose a photo.');
      return;
    }
    setSubmitting(true);
    setError('');
    try {
      const csrfToken = await getCsrfToken();
      const payload = new FormData();
      payload.append('caption', caption);
      payload.append('image', image);
      if (eventId) payload.append('event', eventId);

      const response = await fetch(`${API_BASE_URL}/highlights/`, {
        method: 'POST',
        headers: { 'X-CSRFToken': csrfToken },
        credentials: 'include',
        body: payload,
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || Object.values(data)[0] || 'Could not add highlight.');
      setHighlights((current) => [data, ...current]);
      setCaption('');
      setEventId('');
      setImage(null);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setSubmitting(false);
    }
  };

  const deleteHighlight = async (highlightId) => {
    if (!window.confirm('Delete this highlight?')) return;
    try {
      const csrfToken = await getCsrfToken();
      const response = await fetch(`${API_BASE_URL}/highlights/${highlightId}/`, {
        method: 'DELETE',
        headers: { 'X-CSRFToken': csrfToken },
        credentials: 'include',
      });
      if (!response.ok) {
        const data = await response.json();
        throw new Error(data.error || 'Could not delete highlight.');
      }
      setHighlights((current) => current.filter((highlight) => highlight.id !== highlightId));
    } catch (requestError) {
      setError(requestError.message);
    }
  };

  return (
    <section className="highlight-page">
      <div className="container">
        <div className="highlight-heading">
          <div>
            <p className="events-eyebrow">MEMORIES FROM CAMPUS</p>
            <h1>Program Highlight Moments</h1>
          </div>
          <p>Share a favorite photo and help the community relive each event.</p>
        </div>

        {error && <div className="alert alert-error">{error}</div>}

        <form className="highlight-upload" onSubmit={submitHighlight}>
          <div className="highlight-upload-fields">
            <label>
              <span>Related event</span>
              <select value={eventId} onChange={(event) => setEventId(event.target.value)}>
                <option value="">Community moment</option>
                {pastEvents.map((event) => (
                  <option key={event.id} value={event.id}>{event.title}</option>
                ))}
              </select>
            </label>
            <label>
              <span>Caption</span>
              <input
                value={caption}
                onChange={(event) => setCaption(event.target.value)}
                maxLength="240"
                required
                placeholder="What made this moment special?"
              />
            </label>
            <label>
              <span>Photo</span>
              <input
                type="file"
                accept="image/*"
                onChange={(event) => setImage(event.target.files?.[0] || null)}
                required
              />
            </label>
          </div>
          {preview && <img className="highlight-preview" src={preview} alt="Highlight preview" />}
          <button className="btn btn-primary" type="submit" disabled={submitting}>
            {submitting ? 'Sharing...' : 'Share highlight'}
          </button>
        </form>

        {loading ? (
          <p className="highlight-status">Loading moments...</p>
        ) : highlights.length === 0 ? (
          <div className="highlight-empty">No highlight moments yet. Share the first one.</div>
        ) : (
          <div className="highlight-gallery">
            {highlights.map((highlight) => (
              <article className="highlight-card" key={highlight.id}>
                <img src={highlight.image} alt={highlight.caption} />
                <div className="highlight-card-content">
                  {highlight.event_title && (
                    <p className="highlight-event">{highlight.event_title}</p>
                  )}
                  <h2>{highlight.caption}</h2>
                  <p className="highlight-meta">Shared by {highlight.uploader_name}</p>
                  {currentUser?.id === highlight.uploader_id && (
                    <button
                      className="highlight-delete"
                      type="button"
                      onClick={() => deleteHighlight(highlight.id)}
                    >
                      Delete
                    </button>
                  )}
                </div>
              </article>
            ))}
          </div>
        )}
      </div>
    </section>
  );
};

export default Highlights;
