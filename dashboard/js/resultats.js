let resPage = 1;
const resPerPage = 50;
let resTotal = 0;

document.addEventListener('DOMContentLoaded', () => {
    loadResults();
    loadJobFilter();

    document.getElementById('btn-filter').addEventListener('click', () => {
        resPage = 1;
        loadResults();
    });

    document.getElementById('btn-reset').addEventListener('click', () => {
        document.getElementById('filter-search').value = '';
        document.getElementById('filter-category').value = '';
        document.getElementById('filter-job').value = '';
        resPage = 1;
        loadResults();
    });
});

async function loadJobFilter() {
    try {
        const jobs = await API.get('/jobs', { per_page: 100 });
        const sel = document.getElementById('filter-job');
        jobs.forEach(j => {
            const opt = document.createElement('option');
            opt.value = j.id;
            opt.textContent = `#${j.id} — ${j.keyword} (${j.location})`;
            sel.appendChild(opt);
        });
    } catch (e) {
        console.error(e);
    }
}

async function loadResults() {
    try {
        const params = {
            page: resPage,
            per_page: resPerPage,
            search: document.getElementById('filter-search').value,
            category: document.getElementById('filter-category').value,
            job_id: document.getElementById('filter-job').value,
        };
        const data = await API.get('/results', params);
        resTotal = data.total;
        renderResultsTable(data.items);
        renderPagination(data);
    } catch (e) {
        console.error('Erreur chargement résultats:', e);
    }
}

function renderResultsTable(items) {
    const tbody = document.getElementById('results-tbody');
    if (!items.length) {
        tbody.innerHTML = `
            <tr><td colspan="8" class="empty-state">
                <div class="empty-state__text">Aucun résultat trouvé</div>
            </td></tr>
        `;
        return;
    }
    tbody.innerHTML = items.map(r => `
        <tr style="cursor:pointer;" onclick="openDrawer(${r.id})">
            <td><strong>${escHtml(r.name)}</strong></td>
            <td>${escHtml(r.category) || '—'}</td>
            <td style="max-width:200px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">
                ${escHtml(r.address) || '—'}
            </td>
            <td>${escHtml(r.phone) || '—'}</td>
            <td>
                ${r.website ? `<a href="${escHtml(r.website)}" target="_blank" rel="noopener" onclick="event.stopPropagation()">Lien</a>` : '—'}
            </td>
            <td>${r.rating !== null ? r.rating + ' ★' : '—'}</td>
            <td>${r.review_count !== null ? r.review_count : '—'}</td>
            <td>
                <button class="btn btn--outline btn--sm" onclick="event.stopPropagation(); openDrawer(${r.id})">
                    Détails
                </button>
            </td>
        </tr>
    `).join('');
}

function renderPagination(data) {
    const totalPages = Math.ceil(data.total / data.per_page) || 1;
    document.getElementById('pagination-info').textContent =
        `${data.total.toLocaleString('fr-FR')} résultat(s) — Page ${data.page}/${totalPages}`;

    document.getElementById('btn-prev').disabled = data.page <= 1;
    document.getElementById('btn-next').disabled = data.page >= totalPages;
}

function prevPage() {
    if (resPage > 1) { resPage--; loadResults(); }
}

function nextPage() {
    const totalPages = Math.ceil(resTotal / resPerPage);
    if (resPage < totalPages) { resPage++; loadResults(); }
}

// ── Detail Drawer ──
async function openDrawer(id) {
    try {
        const r = await API.get(`/results/${id}`);
        document.getElementById('drawer-name').textContent = r.name || '—';
        document.getElementById('drawer-category').textContent = r.category || '—';
        document.getElementById('drawer-address').textContent = r.address || '—';
        document.getElementById('drawer-phone').textContent = r.phone || '—';
        document.getElementById('drawer-website').innerHTML =
            r.website ? `<a href="${r.website}" target="_blank" rel="noopener">${r.website}</a>` : '—';
        document.getElementById('drawer-rating').textContent =
            r.rating !== null ? `${r.rating} ★ (${r.review_count || 0} avis)` : '—';
        document.getElementById('drawer-coords').textContent =
            r.lat && r.lng ? `${r.lat}, ${r.lng}` : '—';
        document.getElementById('drawer-maps').innerHTML =
            r.google_maps_url ? `<a href="${r.google_maps_url}" target="_blank" rel="noopener">Ouvrir dans Google Maps</a>` : '—';
        document.getElementById('drawer-placeid').textContent = r.place_id || '—';
        document.getElementById('drawer-date').textContent = formatDate(r.created_at);

        document.getElementById('detail-drawer').classList.add('drawer--open');
        document.getElementById('drawer-overlay').classList.add('drawer-overlay--visible');
    } catch (e) {
        showToast('Erreur lors du chargement des détails', true);
    }
}

function closeDrawer() {
    document.getElementById('detail-drawer').classList.remove('drawer--open');
    document.getElementById('drawer-overlay').classList.remove('drawer-overlay--visible');
}

function exportCsv() {
    const params = {
        search: document.getElementById('filter-search').value,
        category: document.getElementById('filter-category').value,
        job_id: document.getElementById('filter-job').value,
    };
    API.downloadCsv('/results/export', params);
}

function escHtml(str) {
    if (!str) return '';
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}
