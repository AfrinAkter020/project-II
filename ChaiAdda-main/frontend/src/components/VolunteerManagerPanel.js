import React, { useEffect, useState } from 'react';

const API_BASE_URL = 'http://localhost:8000/api';

const VolunteerManagerPanel = ({ event }) => {
  const [applications, setApplications] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    fetch(`${API_BASE_URL}/events/${event.id}/volunteers/`, { credentials: 'include' })
      .then(async (response) => {
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || data.detail || 'Could not load volunteer applications.');
        return data;
      })
      .then(setApplications)
      .catch((requestError) => setError(requestError.message))
      .finally(() => setLoading(false));
  }, [event.id]);

  const updateApplication = (applicationId, field, value) => {
    setApplications((current) => current.map((application) => (
      application.id === applicationId ? { ...application, [field]: value } : application
    )));
  };

  const saveApplication = async (application) => {
    setError('');
    try {
      const csrfResponse = await fetch(`${API_BASE_URL}/csrf-token/`, { credentials: 'include' });
      const { csrfToken } = await csrfResponse.json();
      const response = await fetch(`${API_BASE_URL}/volunteers/${application.id}/manage/`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken },
        credentials: 'include',
        body: JSON.stringify({
          status: application.status,
          assigned_role: application.assigned_role,
          reporting_time: application.reporting_time || null,
          shift_start: application.shift_start || null,
          shift_end: application.shift_end || null,
          duty_zone: application.duty_zone,
          certificate_note: application.certificate_note,
        }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || data.detail || 'Could not save volunteer assignment.');
      setApplications((current) => current.map((item) => item.id === data.id ? data : item));
    } catch (requestError) {
      setError(requestError.message);
    }
  };

  if (loading) return <p className="volunteer-panel-message">Loading applications...</p>;

  return (
    <section className="volunteer-manager-panel" aria-label={`Volunteer applications for ${event.title}`}>
      <h4>Volunteer applications <span>{applications.length}</span></h4>
      {error && <p className="volunteer-panel-error" role="alert">{error}</p>}
      {applications.length === 0 ? (
        <p className="volunteer-panel-message">No applications yet.</p>
      ) : applications.map((application) => (
        <form
          className="volunteer-manager-row"
          key={application.id}
          onSubmit={(submitEvent) => { submitEvent.preventDefault(); saveApplication(application); }}
        >
          <div className="volunteer-applicant-heading">
            <div>
              <strong>{application.user.first_name} {application.user.last_name}</strong>
              <span>{application.user.email} · Requested: {application.requested_role}</span>
            </div>
            <span className={`volunteer-status is-${application.status}`}>{application.status}</span>
          </div>
          {application.skills && <p className="volunteer-skills">{application.skills}</p>}
          <div className="volunteer-assignment-grid">
            <label>Status
              <select value={application.status} onChange={(e) => updateApplication(application.id, 'status', e.target.value)}>
                <option value="pending">Pending</option>
                <option value="approved">Approve</option>
                <option value="rejected">Reject</option>
                <option value="completed">Completed</option>
              </select>
            </label>
            <label>Assigned role
              <input value={application.assigned_role || ''} onChange={(e) => updateApplication(application.id, 'assigned_role', e.target.value)} placeholder="Registration desk" />
            </label>
            <label>Reporting time
              <input type="time" value={application.reporting_time?.slice(0, 5) || ''} onChange={(e) => updateApplication(application.id, 'reporting_time', e.target.value)} />
            </label>
            <label>Shift start
              <input type="time" value={application.shift_start?.slice(0, 5) || ''} onChange={(e) => updateApplication(application.id, 'shift_start', e.target.value)} />
            </label>
            <label>Shift end
              <input type="time" value={application.shift_end?.slice(0, 5) || ''} onChange={(e) => updateApplication(application.id, 'shift_end', e.target.value)} />
            </label>
            <label>Duty zone
              <input value={application.duty_zone || ''} onChange={(e) => updateApplication(application.id, 'duty_zone', e.target.value)} placeholder="Main stage" />
            </label>
          </div>
          <label className="volunteer-certificate-field">Completion note / certificate log
            <input value={application.certificate_note || ''} onChange={(e) => updateApplication(application.id, 'certificate_note', e.target.value)} placeholder="Optional completion record" />
          </label>
          {application.checked_in_at && <p className="volunteer-checkin-note">Checked in: {new Date(application.checked_in_at).toLocaleString()}</p>}
          <button className="btn btn-primary" type="submit">Save review & assignment</button>
        </form>
      ))}
    </section>
  );
};

export default VolunteerManagerPanel;