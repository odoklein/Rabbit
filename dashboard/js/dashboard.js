document.addEventListener('DOMContentLoaded', () => {
    loadStats();
    loadRecentJobs();
    setInterval(() => {
        loadStats();
        loadRecentJobs();
    }, 10000);
});

async function loadStats() {
    try {
        const stats = await API.get('/stats');
        document.getElementById('stat-missions').textContent = stats.total_jobs;
        document.getElementById('stat-resultats').textContent = stats.total_results.toLocaleString('fr-FR');
        document.getElementById('stat-taux').textContent = stats.success_rate + '%';
        document.getElementById('stat-encours').textContent = stats.jobs_en_cours;
    } catch (e) {
        console.error('Erreur chargement stats:', e);
    }
}

async function loadRecentJobs() {
    try {
        const jobs = await API.get('/jobs', { per_page: 8 });
        const feed = document.getElementById('activity-feed');
        if (!jobs.length) {
            feed.innerHTML = `
                <div class="empty-state">
                    <div class="empty-state__text">Aucune activité récente</div>
                </div>
            `;
            return;
        }
        feed.innerHTML = jobs.map(job => `
            <li class="feed__item">
                <div class="feed__dot ${feedDotClass(job.status)}"></div>
                <div class="feed__text">
                    <strong>${job.keyword}</strong> — ${job.location}
                    <br>
                    ${statusPill(job.status)}
                    ${job.records_found ? ` · ${job.records_found} résultat(s)` : ''}
                </div>
                <div class="feed__time">${timeAgo(job.created_at)}</div>
            </li>
        `).join('');
    } catch (e) {
        console.error('Erreur chargement activité:', e);
    }
}
