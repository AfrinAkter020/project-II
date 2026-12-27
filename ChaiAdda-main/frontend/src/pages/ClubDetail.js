import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';

const API_BASE_URL = 'http://localhost:8000/api';

const ClubDetail = () => {
  const { clubId } = useParams();
  const [data, setData] = useState(null);
  const [error, setError] = useState('');

  const getCsrfToken = async () => {
    const response = await fetch(`${API_BASE_URL}/csrf-token/`, { credentials: 'include' });
    return (await response.json()).csrfToken;
  };

  const loadClub = () => {
    fetch(`${API_BASE_URL}/clubs/${clubId}/`, { credentials: 'include' })
      .then(async (response) => {
        const result = await response.json();
        if (!response.ok) throw new Error(result.error || 'Could not load club.');
        setData(result);
      })
      .catch((requestError) => setError(requestError.message));
  };

  useEffect(loadClub, [clubId]);

  const toggleFollow = async () => {
    if (!data) return;
    try {
      const csrfToken = await getCsrfToken();
      const response = await fetch(`${API_BASE_URL}/clubs/${clubId}/follow/`, {
        method: data.club.is_following ? 'DELETE' : 'POST',
        headers: { 'X-CSRFToken': csrfToken },
        credentials: 'include',
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || 'Could not update follow status.');
      setData((current) => ({
        ...current,
        club: { ...current.club, is_following: result.is_following, follower_count: result.follower_count },
      }));
    } catch (requestError) {
      setError(requestError.message);
    }
  };

  if (error) return <div className="container py-16"><div className="alert alert-error">{error}</div></div>;
  if (!data) return <div className="container py-16">Loading club...</div>;

  const { club, upcoming_events: upcoming, past_events: past } = data;
  const renderEvents = (events) => (
    <div className="events-grid">
      {events.map((event) => (
        <article className="event-tile" key={event.id}>
          {event.image && <img src={event.image} alt="" className="event-card-image" />}
          <div style={{ padding: '1.25rem' }}>
            <p className="events-eyebrow">{event.date} • {event.time}</p>
            <h3>{event.title}</h3>
            <p className="text-gray-600">{event.location}</p>
          </div>
        </article>
      ))}
      {events.length === 0 && <p className="text-gray-600">No events in this section.</p>}
    </div>
  );

  return (
    <div>
      {club.cover_image && <img src={club.cover_image} alt="" style={{ width: '100%', height: '260px', objectFit: 'cover' }} />}
      <div className="container py-16">
        <div style={{ display: 'flex', justifyContent: 'space-between', gap: '1rem', alignItems: 'flex-start' }}>
          <div>
            {club.logo && <img src={club.logo} alt="" style={{ width: '96px', height: '96px', objectFit: 'cover', borderRadius: '50%' }} />}
            <p className="events-eyebrow">{club.category}</p>
            <h1>{club.name}</h1>
            <p className="text-gray-600">{club.description}</p>
            {club.contact_name && <p><strong>Contact:</strong> {club.contact_name}</p>}
            {club.contact_email && <p><strong>Email:</strong> {club.contact_email}</p>}
            <p className="text-gray-600">{club.follower_count} followers</p>
          </div>
          <button type="button" className={club.is_following ? 'btn btn-secondary' : 'btn btn-primary'} onClick={toggleFollow}>
            {club.is_following ? 'Following' : 'Follow'}
          </button>
        </div>
        <section style={{ marginTop: '2rem' }}>
          <h2>Upcoming Events</h2>
          {renderEvents(upcoming)}
        </section>
        <section style={{ marginTop: '2rem' }}>
          <h2>Past Events</h2>
          {renderEvents(past)}
        </section>
      </div>
    </div>
  );
};

export default ClubDetail;
