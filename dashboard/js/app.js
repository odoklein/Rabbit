// ── Navigation highlight ──
document.addEventListener('DOMContentLoaded', () => {
    const currentPath = window.location.pathname.replace(/\/$/, '') || '/';
    document.querySelectorAll('.sidebar__link').forEach(link => {
        const href = link.getAttribute('href').replace(/\/$/, '') || '/';
        if (currentPath === href) {
            link.classList.add('sidebar__link--active');
        }
    });

    // Mobile hamburger
    const hamburger = document.querySelector('.hamburger');
    const sidebar = document.querySelector('.sidebar');
    const overlay = document.querySelector('.sidebar-overlay');

    if (hamburger) {
        hamburger.addEventListener('click', () => {
            sidebar.classList.toggle('sidebar--open');
            overlay.classList.toggle('sidebar-overlay--visible');
        });
    }
    if (overlay) {
        overlay.addEventListener('click', () => {
            sidebar.classList.remove('sidebar--open');
            overlay.classList.remove('sidebar-overlay--visible');
        });
    }
});

// ── Utilities ──
function formatDate(iso) {
    if (!iso) return '—';
    const d = new Date(iso);
    const pad = n => String(n).padStart(2, '0');
    return `${pad(d.getDate())}/${pad(d.getMonth() + 1)}/${d.getFullYear()} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

function statusPill(status) {
    const map = {
        en_attente: { cls: 'pill--attente', label: 'En attente' },
        en_cours: { cls: 'pill--cours', label: 'En cours' },
        termine: { cls: 'pill--termine', label: 'Terminé' },
        echoue: { cls: 'pill--echoue', label: 'Échoué' },
    };
    const s = map[status] || { cls: 'pill--attente', label: status };
    return `<span class="pill ${s.cls}">${s.label}</span>`;
}

function feedDotClass(status) {
    const map = {
        en_attente: 'feed__dot--attente',
        en_cours: 'feed__dot--cours',
        termine: 'feed__dot--termine',
        echoue: 'feed__dot--echoue',
    };
    return map[status] || 'feed__dot--attente';
}

function showToast(msg, isError = false) {
    let toast = document.getElementById('toast');
    if (!toast) {
        toast = document.createElement('div');
        toast.id = 'toast';
        toast.className = 'toast';
        document.body.appendChild(toast);
    }
    toast.textContent = msg;
    toast.className = `toast ${isError ? 'toast--error' : ''} toast--visible`;
    setTimeout(() => {
        toast.classList.remove('toast--visible');
    }, 3000);
}

function timeAgo(iso) {
    if (!iso) return '';
    const diff = (Date.now() - new Date(iso).getTime()) / 1000;
    if (diff < 60) return "À l'instant";
    if (diff < 3600) return `Il y a ${Math.floor(diff / 60)} min`;
    if (diff < 86400) return `Il y a ${Math.floor(diff / 3600)}h`;
    return formatDate(iso);
}
