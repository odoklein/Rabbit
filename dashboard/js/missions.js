let currentPage = 1;
let currentFilter = '';
let pollInterval = null;

document.addEventListener('DOMContentLoaded', () => {
    loadJobs();
    startPolling();

    document.getElementById('filter-status').addEventListener('change', (e) => {
        currentFilter = e.target.value;
        currentPage = 1;
        loadJobs();
    });
});

function startPolling() {
    pollInterval = setInterval(loadJobs, 5000);
}

async function loadJobs() {
    try {
        const params = { page: currentPage, per_page: 20 };
        if (currentFilter) params.status = currentFilter;
        const jobs = await API.get('/jobs', params);
        renderJobsTable(jobs);
    } catch (e) {
        console.error('Erreur chargement missions:', e);
    }
}

function renderJobsTable(jobs) {
    const tbody = document.getElementById('jobs-tbody');
    if (!jobs.length) {
        tbody.innerHTML = `
            <tr><td colspan="7" class="empty-state">
                <div class="empty-state__text">Aucune mission trouvée</div>
            </td></tr>
        `;
        return;
    }
    tbody.innerHTML = jobs.map(job => {
        const progress = job.max_results > 0
            ? Math.min(100, Math.round((job.records_found / job.max_results) * 100))
            : 0;
        const progressCls = job.status === 'termine' ? 'progress-bar__fill--success' : '';

        return `
            <tr>
                <td>#${job.id}</td>
                <td><strong>${escHtml(job.keyword)}</strong></td>
                <td>${escHtml(job.location)}</td>
                <td>${statusPill(job.status)}</td>
                <td>
                    <div style="display:flex;align-items:center;gap:8px;">
                        <div class="progress-bar" style="width:80px;">
                            <div class="progress-bar__fill ${progressCls}" style="width:${progress}%"></div>
                        </div>
                        <span style="font-size:12px;">${job.records_found}/${job.max_results}</span>
                    </div>
                </td>
                <td>${formatDate(job.created_at)}</td>
                <td>
                    ${job.status === 'en_cours' ? `
                        <button class="btn btn--danger btn--sm" onclick="cancelJob(${job.id})">
                            Annuler
                        </button>
                    ` : ''}
                    ${job.status === 'echoue' && job.error_message ? `
                        <span title="${escHtml(job.error_message)}" style="cursor:help;color:var(--danger);">
                            ⚠
                        </span>
                    ` : ''}
                </td>
            </tr>
        `;
    }).join('');
}

// ── New Job Modal ──
function openNewJobModal() {
    document.getElementById('new-job-modal').classList.add('modal-overlay--visible');
    document.getElementById('input-keyword').focus();
}

function closeNewJobModal() {
    document.getElementById('new-job-modal').classList.remove('modal-overlay--visible');
    document.getElementById('form-new-job').reset();
}

async function submitNewJob(e) {
    e.preventDefault();
    const btn = document.getElementById('btn-submit-job');
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span> Lancement...';

    try {
        const payload = {
            keyword: document.getElementById('input-keyword').value.trim(),
            location: document.getElementById('input-location').value.trim(),
            radius: parseInt(document.getElementById('input-radius').value) || 5000,
            max_results: parseInt(document.getElementById('input-max-results').value) || 100,
        };

        if (!payload.keyword || !payload.location) {
            showToast('Veuillez remplir le mot-clé et la localisation', true);
            return;
        }

        await API.post('/jobs', payload);
        showToast('Mission lancée avec succès !');
        closeNewJobModal();
        loadJobs();
    } catch (e) {
        showToast(e.message || 'Erreur lors du lancement', true);
    } finally {
        btn.disabled = false;
        btn.textContent = 'Lancer la mission';
    }
}

async function cancelJob(id) {
    if (!confirm('Annuler cette mission ?')) return;
    try {
        await API.delete(`/jobs/${id}`);
        showToast('Mission annulée');
        loadJobs();
    } catch (e) {
        showToast(e.message, true);
    }
}

function escHtml(str) {
    if (!str) return '';
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}
