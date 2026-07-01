const API = {
    baseUrl: '/api',

    async get(path, params = {}) {
        const url = new URL(this.baseUrl + path, window.location.origin);
        Object.entries(params).forEach(([k, v]) => {
            if (v !== null && v !== undefined && v !== '') {
                url.searchParams.set(k, v);
            }
        });
        const resp = await fetch(url);
        if (!resp.ok) {
            const err = await resp.json().catch(() => ({}));
            throw new Error(err.detail || `Erreur ${resp.status}`);
        }
        return resp.json();
    },

    async post(path, body) {
        const resp = await fetch(this.baseUrl + path, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
        });
        if (!resp.ok) {
            const err = await resp.json().catch(() => ({}));
            throw new Error(err.detail || `Erreur ${resp.status}`);
        }
        return resp.json();
    },

    async put(path, body) {
        const resp = await fetch(this.baseUrl + path, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
        });
        if (!resp.ok) {
            const err = await resp.json().catch(() => ({}));
            throw new Error(err.detail || `Erreur ${resp.status}`);
        }
        return resp.json();
    },

    async delete(path) {
        const resp = await fetch(this.baseUrl + path, {
            method: 'DELETE',
        });
        if (!resp.ok) {
            const err = await resp.json().catch(() => ({}));
            throw new Error(err.detail || `Erreur ${resp.status}`);
        }
        return resp.json();
    },

    downloadCsv(path, params = {}) {
        const url = new URL(this.baseUrl + path, window.location.origin);
        Object.entries(params).forEach(([k, v]) => {
            if (v !== null && v !== undefined && v !== '') {
                url.searchParams.set(k, v);
            }
        });
        window.open(url.toString(), '_blank');
    },
};
