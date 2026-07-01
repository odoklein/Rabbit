document.addEventListener('DOMContentLoaded', () => {
    loadProxyStatus();
});

async function loadProxyStatus() {
    const btn = document.getElementById('btn-test-proxy');
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span> Test en cours...';

    try {
        const data = await API.get('/proxies');
        document.getElementById('proxy-url').textContent = data.url;
        document.getElementById('proxy-status').innerHTML =
            `<span class="status-dot status-dot--${data.status}"></span>${data.status === 'actif' ? 'Actif' : 'Inactif'}`;
        document.getElementById('proxy-checked').textContent =
            data.last_checked ? formatDate(data.last_checked) : '—';
    } catch (e) {
        document.getElementById('proxy-status').innerHTML =
            '<span class="status-dot status-dot--inactif"></span>Erreur';
        showToast('Erreur de connexion au proxy', true);
    } finally {
        btn.disabled = false;
        btn.textContent = 'Tester la connexion';
    }
}
