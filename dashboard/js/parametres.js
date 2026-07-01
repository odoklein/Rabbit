document.addEventListener('DOMContentLoaded', () => {
    loadSettings();
});

async function loadSettings() {
    try {
        const settings = await API.get('/settings');
        const map = {};
        settings.forEach(s => { map[s.key] = s.value; });

        document.getElementById('set-max-results').value = map.max_results_default || '100';
        document.getElementById('set-concurrency').value = map.concurrency || '4';
        document.getElementById('set-delay').value = map.download_delay || '2.0';
        document.getElementById('set-radius').value = map.radius_default || '5000';
        document.getElementById('set-proxy').checked = (map.proxy_rotation || 'true') === 'true';
    } catch (e) {
        showToast('Erreur de chargement des paramètres', true);
    }
}

async function saveSettings(e) {
    e.preventDefault();
    const btn = document.getElementById('btn-save-settings');
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span> Enregistrement...';

    try {
        await API.put('/settings', {
            settings: {
                max_results_default: document.getElementById('set-max-results').value,
                concurrency: document.getElementById('set-concurrency').value,
                download_delay: document.getElementById('set-delay').value,
                radius_default: document.getElementById('set-radius').value,
                proxy_rotation: document.getElementById('set-proxy').checked ? 'true' : 'false',
            }
        });
        showToast('Paramètres enregistrés');
    } catch (e) {
        showToast(e.message || 'Erreur lors de la sauvegarde', true);
    } finally {
        btn.disabled = false;
        btn.textContent = 'Enregistrer';
    }
}
