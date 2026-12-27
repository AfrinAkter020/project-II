import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';

const API_BASE_URL = 'http://localhost:8000/api';

const CreateClub = () => {
  const navigate = useNavigate();
  const [formData, setFormData] = useState({
    name: '',
    category: 'Student Club',
    description: '',
    contact_name: '',
    contact_email: '',
  });
  const [logoFile, setLogoFile] = useState(null);
  const [coverFile, setCoverFile] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleChange = (event) => {
    setFormData({ ...formData, [event.target.name]: event.target.value });
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError('');
    setLoading(true);

    try {
      const csrfResponse = await fetch(`${API_BASE_URL}/csrf-token/`, { credentials: 'include' });
      const csrfData = await csrfResponse.json();
      const payload = new FormData();
      Object.entries(formData).forEach(([key, value]) => payload.append(key, value));
      if (logoFile) payload.append('logo', logoFile);
      if (coverFile) payload.append('cover_image', coverFile);

      const response = await fetch(`${API_BASE_URL}/clubs/create/`, {
        method: 'POST',
        headers: { 'X-CSRFToken': csrfData.csrfToken },
        credentials: 'include',
        body: payload,
      });
      const data = await response.json();
      if (!response.ok) {
        const firstError = Object.values(data)[0];
        throw new Error(Array.isArray(firstError) ? firstError[0] : firstError || data.error || 'Could not create club.');
      }
      navigate(`/clubs/${data.id}`);
    } catch (requestError) {
      setError(requestError.message || 'Could not create club.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="py-16">
      <div className="container">
        <div style={{ maxWidth: '680px', margin: '0 auto' }}>
          <div className="card">
            <div className="card-header">
              <h1 className="text-2xl font-bold">Create Club</h1>
              <p className="text-gray-600 mt-2">Create an official campus club profile.</p>
            </div>
            <div className="card-body">
              {error && <div className="alert alert-error">{error}</div>}
              <form onSubmit={handleSubmit}>
                <div className="form-group">
                  <label className="form-label" htmlFor="club-name">Club Name</label>
                  <input id="club-name" name="name" className="form-input" value={formData.name} onChange={handleChange} required />
                </div>
                <div className="form-group">
                  <label className="form-label" htmlFor="club-category">Category</label>
                  <input id="club-category" name="category" className="form-input" value={formData.category} onChange={handleChange} required />
                </div>
                <div className="form-group">
                  <label className="form-label" htmlFor="club-description">Description</label>
                  <textarea id="club-description" name="description" className="form-input" rows="5" value={formData.description} onChange={handleChange} />
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="form-group">
                    <label className="form-label" htmlFor="club-contact-name">Contact Name</label>
                    <input id="club-contact-name" name="contact_name" className="form-input" value={formData.contact_name} onChange={handleChange} />
                  </div>
                  <div className="form-group">
                    <label className="form-label" htmlFor="club-contact-email">Official Email</label>
                    <input id="club-contact-email" name="contact_email" type="email" className="form-input" value={formData.contact_email} onChange={handleChange} />
                  </div>
                </div>
                <div className="form-group">
                  <label className="form-label" htmlFor="club-logo">Club Logo</label>
                  <input id="club-logo" className="form-input" type="file" accept="image/*" onChange={(event) => setLogoFile(event.target.files?.[0] || null)} />
                </div>
                <div className="form-group">
                  <label className="form-label" htmlFor="club-cover">Cover Image</label>
                  <input id="club-cover" className="form-input" type="file" accept="image/*" onChange={(event) => setCoverFile(event.target.files?.[0] || null)} />
                </div>
                <button type="submit" className="btn btn-primary" disabled={loading} style={{ width: '100%' }}>
                  {loading ? 'Creating Club...' : 'Create Club'}
                </button>
              </form>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default CreateClub;
