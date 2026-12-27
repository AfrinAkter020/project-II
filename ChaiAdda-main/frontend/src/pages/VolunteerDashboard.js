import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';

const API_BASE_URL = 'http://localhost:8000/api';

const VolunteerDashboard = () => {
  const [applications, setApplications] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadApplications = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/volunteers/mine/`, { credentials: 'include' });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || data.error || 'Could not load your volunteer history.');
      setApplications(data);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadApplications(); }, []);

  const checkIn = async (application) => {
    setError('');
    try {
      const csrfResponse = await fetch(`${API_BASE_URL}/csrf-token/`, { credentials: 'include' });
      const { csrfToken } = await csrfResponse.json();
      const response = await fetch(`${API_BASE_URL}/volunteers/${application.id}/check-in/`, {
        method: 'POST',
        headers: { 'X-CSRFToken': csrfToken },
        credentials: 'include',
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || data.detail || 'Could not check in.');
      setApplications((current) => current.map((item) => item.id === data.id ? data : item));
    } catch (requestError) {
      setError(requestError.message);
    }
  };

  return (
    <section className="volunteer-dashboard container">
      <header className="volunteer-dashboard-heading">
        <div>
          <p className="events-eyebrow">YOUR CONTRIBUTION</p>
          <h1>Volunteer dashboard</h1>
        </div>
        <Link className="btn btn-secondary" to="/">Browse events</Link>
      </header>
      {error && <div className="alert alert-error" role="alert">{error}</div>}
      {loading ? <p>Loading your volunteer history...</p> : applications.length === 0 ? (
        <div className="event-empty-state">No volunteer applications yet.</div>
      ) : (
        <div className="volunteer-dashboard-list">
          {applications.map((application) => (
            <article className="volunteer-dashboard-item" key={application.id}>
              <div className="volunteer-dashboard-title">
                <div>
                  <p className="volunteer-event-date">{application.event_date} · {application.event_time}</p>
                  <h2>{application.event_title}</h2>
                  <p>{application.event_location}</p>
                </div>
                <span className={`volunteer-status is-${application.status}`}>{application.status}</span>
              </div>
              <dl className="volunteer-duty-details">
                <div><dt>Requested</dt><dd>{application.requested_role}</dd></div>
                <div><dt>Assigned duty</dt><dd>{application.assigned_role || 'Awaiting assignment'}</dd></div>
                <div><dt>Reporting</dt><dd>{application.reporting_time?.slice(0, 5) || 'Not set'}</dd></div>
                <div><dt>Shift</dt><dd>{application.shift_start && application.shift_end ? `${application.shift_start.slice(0, 5)}-${application.shift_end.slice(0, 5)}` : 'Not set'}</dd></div>
                <div><dt>Duty zone</dt><dd>{application.duty_zone || 'Not set'}</dd></div>
                <div><dt>Check-in</dt><dd>{application.checked_in_at ? new Date(application.checked_in_at).toLocaleString() : 'Not checked in'}</dd></div>
              </dl>
              {application.certificate_note && <p className="volunteer-certificate-note">Completion record: {application.certificate_note}</p>}
              {application.status === 'approved' && !application.checked_in_at && (
                <button className="btn btn-primary" type="button" onClick={() => checkIn(application)}>Volunteer duty check-in</button>
              )}
              {application.status === 'completed' && <p className="volunteer-completed-note">Volunteer duty completed</p>}
            </article>
          ))}
        </div>
      )}
    </section>
  );
};

export default VolunteerDashboard;