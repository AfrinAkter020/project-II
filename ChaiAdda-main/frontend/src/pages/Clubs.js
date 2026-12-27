import React, { useEffect, useState } from 'react';
import ClubManagementCard from '../components/ClubManagementCard';

const API_BASE_URL = 'http://localhost:8000/api';

const Clubs = () => {
  const [clubs, setClubs] = useState([]);
  const [error, setError] = useState('');

  useEffect(() => {
    fetch(`${API_BASE_URL}/clubs/`, { credentials: 'include' })
      .then(async (response) => {
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || 'Could not load clubs.');
        setClubs(data);
      })
      .catch((requestError) => setError(requestError.message));
  }, []);

  return (
    <div className="container py-16">
      <div className="events-section-heading">
        <div>
          <p className="events-eyebrow">CAMPUS COMMUNITY</p>
          <h2>Clubs</h2>
        </div>
      </div>
      {error && <div className="alert alert-error">{error}</div>}
      <div className="events-grid">
        {clubs.map((club) => (
          <ClubManagementCard
            key={club.id}
            club={club}
            showFollowers
            imageClassName="event-card-image"
            viewButtonStyle={{ marginTop: '1rem' }}
            onUpdate={(updatedClub) => setClubs((current) => current.map((item) => (item.id === updatedClub.id ? updatedClub : item)))}
            onDelete={(clubId) => setClubs((current) => current.filter((item) => item.id !== clubId))}
          />
        ))}
      </div>
    </div>
  );
};

export default Clubs;
