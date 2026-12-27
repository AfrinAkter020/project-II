import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';

const API_BASE_URL = 'http://localhost:8000/api';

const ClubManagementCard = ({
  club,
  onUpdate,
  onDelete,
  showFollowers = false,
  imageClassName = 'event-card-image',
  viewButtonClassName = 'btn btn-primary',
  viewButtonLabel = 'View Club',
  viewButtonStyle,
}) => {
  const { user } = useAuth();
  const [isEditing, setIsEditing] = useState(false);
  const [formData, setFormData] = useState(null);
  const [logoFile, setLogoFile] = useState(null);
  const [coverFile, setCoverFile] = useState(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const isAdmin = user && (user.is_admin || user.is_superuser);

  const getCsrfToken = async () => {
    const response = await fetch(`${API_BASE_URL}/csrf-token/`, { credentials: 'include' });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || 'Could not get a CSRF token.');
    return data.csrfToken;
  };

  const startEditing = () => {
    setError('');
    setFormData({
      name: club.name,
      category: club.category,
      description: club.description || '',
      contact_name: club.contact_name || '',
      contact_email: club.contact_email || '',
    });
    setLogoFile(null);
    setCoverFile(null);
    setIsEditing(true);
  };

  const updateClub = async (event) => {
    event.preventDefault();
    setError('');
    setBusy(true);
    try {
      const csrfToken = await getCsrfToken();
      const payload = new FormData();
      Object.entries(formData).forEach(([key, value]) => payload.append(key, value));
      if (logoFile) payload.append('logo', logoFile);
      if (coverFile) payload.append('cover_image', coverFile);

      const response = await fetch(`${API_BASE_URL}/clubs/${club.id}/manage/`, {
        method: 'PATCH',
        headers: { 'X-CSRFToken': csrfToken },
        credentials: 'include',
        body: payload,
      });
      const data = await response.json();
      if (!response.ok) {
        const firstError = Object.values(data).find((value) => value != null);
        throw new Error(Array.isArray(firstError) ? firstError[0] : firstError || 'Could not update club.');
      }
      onUpdate(data);
      setIsEditing(false);
      setFormData(null);
      setLogoFile(null);
      setCoverFile(null);
    } catch (requestError) {
      setError(requestError.message || 'Could not update club.');
    } finally {
      setBusy(false);
    }
  };

  const deleteClub = async () => {
    if (!window.confirm(`Archive "${club.name}"? It will disappear from the club list.`)) return;
    setError('');
    setBusy(true);
    try {
      const csrfToken = await getCsrfToken();
      const response = await fetch(`${API_BASE_URL}/clubs/${club.id}/manage/`, {
        method: 'DELETE',
        headers: { 'X-CSRFToken': csrfToken },
        credentials: 'include',
      });
      if (!response.ok) {
        const data = await response.json();
        throw new Error(data.error || 'Could not archive club.');
      }
      onDelete(club.id);
    } catch (requestError) {
      setError(requestError.message || 'Could not archive club.');
    } finally {
      setBusy(false);
    }
  };

  const handleChange = (event) => {
    setFormData((current) => ({ ...current, [event.target.name]: event.target.value }));
  };

  return (
    <article className="event-tile">
      {club.logo && <img className={imageClassName} src={club.logo} alt={club.name} />}
      <div style={{ padding: '1.25rem' }}>
        <h3>{club.name}</h3>
        {error && <div className="alert alert-error">{error}</div>}
        {isEditing ? (
          <form onSubmit={updateClub}>
            <div className="form-group">
              <label className="form-label" htmlFor={`club-name-${club.id}`}>Club Name</label>
              <input id={`club-name-${club.id}`} name="name" className="form-input" value={formData.name} onChange={handleChange} required />
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor={`club-category-${club.id}`}>Category</label>
              <input id={`club-category-${club.id}`} name="category" className="form-input" value={formData.category} onChange={handleChange} required />
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor={`club-description-${club.id}`}>Description</label>
              <textarea id={`club-description-${club.id}`} name="description" className="form-input" rows="3" value={formData.description} onChange={handleChange} />
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor={`club-contact-name-${club.id}`}>Contact Name</label>
              <input id={`club-contact-name-${club.id}`} name="contact_name" className="form-input" value={formData.contact_name} onChange={handleChange} />
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor={`club-contact-email-${club.id}`}>Contact Email</label>
              <input id={`club-contact-email-${club.id}`} name="contact_email" type="email" className="form-input" value={formData.contact_email} onChange={handleChange} />
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor={`club-logo-${club.id}`}>Replace Logo</label>
              <input id={`club-logo-${club.id}`} className="form-input" type="file" accept="image/*" onChange={(event) => setLogoFile(event.target.files?.[0] || null)} />
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor={`club-cover-${club.id}`}>Replace Cover Image</label>
              <input id={`club-cover-${club.id}`} className="form-input" type="file" accept="image/*" onChange={(event) => setCoverFile(event.target.files?.[0] || null)} />
            </div>
            <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
              <button className="btn btn-primary" type="submit" disabled={busy}>
                {busy ? 'Saving...' : 'Save'}
              </button>
              <button className="btn btn-secondary" type="button" disabled={busy} onClick={() => setIsEditing(false)}>
                Cancel
              </button>
            </div>
          </form>
        ) : (
          <>
            <p>{club.category}</p>
            {club.description && <p className="text-gray-600">{club.description}</p>}
            {showFollowers && <p className="text-gray-600">{club.follower_count} followers</p>}
            <Link to={`/clubs/${club.id}`} className={viewButtonClassName} style={viewButtonStyle}>
              {viewButtonLabel}
            </Link>
            {isAdmin && (
              <div style={{ display: 'flex', gap: '0.5rem', marginTop: '0.75rem', flexWrap: 'wrap' }}>
                <button className="btn btn-secondary" type="button" disabled={busy} onClick={startEditing}>
                  Edit
                </button>
                <button className="btn btn-secondary" type="button" disabled={busy} onClick={deleteClub}>
                  {busy ? 'Working...' : 'Delete'}
                </button>
              </div>
            )}
          </>
        )}
      </div>
    </article>
  );
};

export default ClubManagementCard;
