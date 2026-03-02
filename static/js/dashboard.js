/**
 * IntelliCrime - Dashboard JavaScript Module
 * Real-time updates, camera controls, alert management, and charts.
 */

// ============================================
// Global State
// ============================================
const IntelliCrime = {
    cameraActive: false,
    detectionActive: false,
    lastAlertTime: 0,
    alertSoundEnabled: true,
    refreshInterval: 3000, // 3 seconds
    intervals: {},
    charts: {},
};

// ============================================
// CSRF Token Helper
// ============================================
function getCSRFToken() {
    const el = document.querySelector('[name=csrfmiddlewaretoken]');
    if (el) return el.value;
    const cookie = document.cookie.split(';').find(c => c.trim().startsWith('csrftoken='));
    if (cookie) return cookie.split('=')[1];
    return '';
}

// ============================================
// API Helpers
// ============================================
async function apiGet(url) {
    try {
        const response = await fetch(url, {
            headers: { 'X-Requested-With': 'XMLHttpRequest' }
        });
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return await response.json();
    } catch (err) {
        console.warn(`API GET ${url} failed:`, err.message);
        return null;
    }
}

async function apiPost(url, data = {}) {
    try {
        const formData = new FormData();
        Object.entries(data).forEach(([k, v]) => formData.append(k, v));

        const response = await fetch(url, {
            method: 'POST',
            headers: {
                'X-CSRFToken': getCSRFToken(),
                'X-Requested-With': 'XMLHttpRequest',
            },
            body: formData,
        });
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return await response.json();
    } catch (err) {
        console.warn(`API POST ${url} failed:`, err.message);
        return null;
    }
}

// ============================================
// Alert Sound System
// ============================================
function playAlertSound() {
    if (!IntelliCrime.alertSoundEnabled) return;
    try {
        const audio = document.getElementById('alert-sound');
        if (audio) {
            audio.currentTime = 0;
            audio.play().catch(() => {});
        }
    } catch (e) {}
}

function showAlertBanner(alert) {
    const now = Date.now();
    if (now - IntelliCrime.lastAlertTime < 5000) return;
    IntelliCrime.lastAlertTime = now;

    const banner = document.getElementById('alert-banner');
    if (!banner) return;

    const alertText = document.getElementById('alert-text');
    const alertDetail = document.getElementById('alert-detail');

    if (alertText) alertText.textContent = alert.description || 'CRIME DETECTED';
    if (alertDetail) {
        alertDetail.textContent = `Confidence: ${(alert.confidence * 100).toFixed(1)}% | ${new Date(alert.timestamp).toLocaleString()}`;
    }

    banner.classList.remove('hidden');
    playAlertSound();

    // Auto dismiss after 8s
    setTimeout(() => dismissAlert(), 8000);
}

function dismissAlert() {
    const banner = document.getElementById('alert-banner');
    if (banner) banner.classList.add('hidden');
}

// ============================================
// Real-time Data Refresh
// ============================================
async function refreshAlerts() {
    const data = await apiGet('/api/alerts/');
    if (!data) return;

    // Update badge
    const badge = document.getElementById('alert-badge');
    const countEl = document.getElementById('alert-count');
    const activeCountEl = document.getElementById('active-alert-count');

    if (badge && countEl) {
        if (data.count > 0) {
            badge.classList.remove('hidden');
            countEl.textContent = data.count;
        } else {
            badge.classList.add('hidden');
        }
    }

    if (activeCountEl) {
        activeCountEl.textContent = `${data.count} active`;
    }

    // Show banner for critical alerts
    if (data.alerts && data.alerts.length > 0) {
        const critical = data.alerts.find(a => a.severity === 'critical' || a.severity === 'high');
        if (critical) showAlertBanner(critical);
    }

    // Render alert list on dashboard
    renderAlertList(data.alerts || []);
}

function renderAlertList(alerts) {
    const container = document.getElementById('alert-list');
    if (!container) return;

    if (alerts.length === 0) {
        container.innerHTML = `
            <div class="text-center text-gray-600 py-8">
                <span class="text-4xl">✅</span>
                <p class="mt-2 text-sm">No active alerts</p>
            </div>`;
        return;
    }

    container.innerHTML = alerts.map(a => `
        <div class="p-3 rounded-xl border animate-slide-up
            ${a.severity === 'critical' ? 'bg-red-900/20 border-red-800/50 alert-glow' :
              a.severity === 'high' ? 'bg-orange-900/20 border-orange-800/50' :
              a.severity === 'medium' ? 'bg-yellow-900/20 border-yellow-800/50' :
              'bg-dark-600 border-gray-700/50'}">
            <div class="flex items-start justify-between">
                <div class="flex-1">
                    <p class="text-sm font-medium text-white">${escapeHtml(a.description)}</p>
                    <p class="text-xs text-gray-500 mt-1">
                        Confidence: ${(a.confidence * 100).toFixed(1)}%
                    </p>
                    <p class="text-xs text-gray-600 mt-0.5">${new Date(a.timestamp).toLocaleString()}</p>
                </div>
                <button onclick="acknowledgeAlert(${a.id})"
                        class="text-xs text-gray-500 hover:text-white ml-2 mt-1" title="Dismiss">✕</button>
            </div>
        </div>
    `).join('');
}

async function acknowledgeAlert(id) {
    await apiPost(`/api/alerts/${id}/acknowledge/`);
    refreshAlerts();
}

async function refreshStats() {
    const data = await apiGet('/api/stats/');
    if (!data) return;

    // Update stat cards
    setTextIfExists('stat-total', data.total_incidents);
    setTextIfExists('stat-today', data.today_incidents);
    setTextIfExists('stat-critical', data.critical_alerts);
    setTextIfExists('stat-weekly', data.weekly_incidents);

    // Update weekly chart
    if (data.daily_trend && IntelliCrime.charts.weekly) {
        updateWeeklyChart(data.daily_trend);
    }
}

async function refreshCameraStatus() {
    const data = await apiGet('/api/camera/status/');
    if (!data) return;

    setTextIfExists('fps-display', `FPS: ${data.fps}`);
}

async function refreshIncidentsList() {
    const data = await apiGet('/api/incidents/?limit=10');
    if (!data) return;

    const container = document.getElementById('incidents-list-dynamic');
    if (!container) return;

    if (data.incidents.length === 0) {
        container.innerHTML = `
            <div class="p-8 text-center text-gray-600">
                <span class="text-4xl">📭</span>
                <p class="mt-2 text-sm">No incidents recorded yet</p>
            </div>`;
        return;
    }

    container.innerHTML = data.incidents.map(inc => {
        const severityClass = {
            critical: 'bg-red-900/50 text-red-400',
            high: 'bg-orange-900/50 text-orange-400',
            medium: 'bg-yellow-900/50 text-yellow-400',
            low: 'bg-blue-900/50 text-blue-400',
        }[inc.severity] || 'bg-gray-900/50 text-gray-400';

        const icon = {
            critical: '🔴', high: '🟠', medium: '🟡', low: '🔵'
        }[inc.severity] || '⚪';

        const timeAgo = getTimeAgo(new Date(inc.timestamp));

        return `
            <div class="p-4 hover:bg-dark-600/30 transition flex items-center space-x-4">
                ${inc.image
                    ? `<img src="${inc.image}" alt="" class="w-12 h-12 rounded-lg object-cover border border-gray-700">`
                    : `<div class="w-12 h-12 rounded-lg bg-dark-600 flex items-center justify-center text-lg">${icon}</div>`
                }
                <div class="flex-1 min-w-0">
                    <p class="text-sm font-medium text-white truncate">${escapeHtml(inc.type_display)}</p>
                    <p class="text-xs text-gray-500">${timeAgo} · ${inc.confidence}%</p>
                </div>
                <span class="text-xs px-2 py-1 rounded-full ${severityClass}">
                    ${inc.severity}
                </span>
            </div>`;
    }).join('');
}

// ============================================
// Camera Controls
// ============================================
async function startCamera(deviceIndex = 0) {
    const data = await apiPost('/camera/start/', { device_index: deviceIndex });
    if (!data) {
        showToast('Failed to connect to camera', 'error');
        return;
    }

    if (data.status === 'ok') {
        IntelliCrime.cameraActive = true;
        IntelliCrime.detectionActive = true;

        const feed = document.getElementById('camera-feed');
        const placeholder = document.getElementById('camera-placeholder');
        const btnStart = document.getElementById('btn-start');
        const btnStop = document.getElementById('btn-stop');
        const btnToggle = document.getElementById('btn-toggle');
        const statusDot = document.getElementById('status-dot');
        const statusText = document.getElementById('status-text');

        if (feed) {
            feed.src = '/camera/feed/';
            feed.classList.remove('hidden');
        }
        if (placeholder) placeholder.classList.add('hidden');
        if (btnStart) btnStart.classList.add('hidden');
        if (btnStop) btnStop.classList.remove('hidden');
        if (btnToggle) {
            btnToggle.classList.remove('hidden');
            btnToggle.textContent = '🧠 AI: ON';
            btnToggle.className = 'px-4 py-1.5 bg-cyber-green/20 text-cyber-green text-xs font-medium rounded-lg hover:bg-cyber-green/30 transition';
        }
        if (statusDot) statusDot.className = 'status-dot status-online';
        if (statusText) {
            statusText.textContent = 'Online';
            statusText.className = 'text-xs text-cyber-green';
        }

        showToast('Camera started successfully', 'success');
    } else {
        showToast('Failed to start camera: ' + (data.message || 'Unknown error'), 'error');
    }
}

async function stopCamera() {
    const data = await apiPost('/camera/stop/');
    IntelliCrime.cameraActive = false;
    IntelliCrime.detectionActive = false;

    const feed = document.getElementById('camera-feed');
    const placeholder = document.getElementById('camera-placeholder');
    const btnStart = document.getElementById('btn-start');
    const btnStop = document.getElementById('btn-stop');
    const btnToggle = document.getElementById('btn-toggle');
    const statusDot = document.getElementById('status-dot');
    const statusText = document.getElementById('status-text');

    if (feed) {
        feed.src = '';
        feed.classList.add('hidden');
    }
    if (placeholder) placeholder.classList.remove('hidden');
    if (btnStart) btnStart.classList.remove('hidden');
    if (btnStop) btnStop.classList.add('hidden');
    if (btnToggle) btnToggle.classList.add('hidden');
    if (statusDot) statusDot.className = 'status-dot status-offline';
    if (statusText) {
        statusText.textContent = 'Offline';
        statusText.className = 'text-xs text-gray-500';
    }

    showToast('Camera stopped', 'info');
}

async function toggleDetection() {
    const data = await apiPost('/camera/toggle-detection/');
    if (!data) return;

    IntelliCrime.detectionActive = data.detection_active;
    const btn = document.getElementById('btn-toggle');
    if (btn) {
        if (data.detection_active) {
            btn.textContent = '🧠 AI: ON';
            btn.className = 'px-4 py-1.5 bg-cyber-green/20 text-cyber-green text-xs font-medium rounded-lg hover:bg-cyber-green/30 transition';
        } else {
            btn.textContent = '🧠 AI: OFF';
            btn.className = 'px-4 py-1.5 bg-cyber-red/20 text-cyber-red text-xs font-medium rounded-lg hover:bg-cyber-red/30 transition';
        }
    }
}

// ============================================
// Charts
// ============================================
function initWeeklyChart() {
    const canvas = document.getElementById('weeklyChart');
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    IntelliCrime.charts.weekly = new Chart(ctx, {
        type: 'line',
        data: {
            labels: [],
            datasets: [{
                label: 'Incidents',
                data: [],
                borderColor: '#00d4ff',
                backgroundColor: 'rgba(0, 212, 255, 0.1)',
                fill: true,
                tension: 0.4,
                pointBackgroundColor: '#00d4ff',
                pointBorderColor: '#0a0a0f',
                pointBorderWidth: 2,
                pointRadius: 4,
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
                x: {
                    grid: { color: 'rgba(255,255,255,0.03)' },
                    ticks: { color: '#666', font: { size: 10 } },
                },
                y: {
                    beginAtZero: true,
                    grid: { color: 'rgba(255,255,255,0.03)' },
                    ticks: { color: '#666', font: { size: 10 }, stepSize: 1 },
                }
            }
        }
    });
}

function updateWeeklyChart(data) {
    const chart = IntelliCrime.charts.weekly;
    if (!chart) return;

    chart.data.labels = data.map(d => {
        const date = new Date(d.date);
        return date.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' });
    });
    chart.data.datasets[0].data = data.map(d => d.count);
    chart.update('none');
}

// ============================================
// Utility Functions
// ============================================
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text || '';
    return div.innerHTML;
}

function setTextIfExists(id, value) {
    const el = document.getElementById(id);
    if (el) el.textContent = value;
}

function getTimeAgo(date) {
    const seconds = Math.floor((new Date() - date) / 1000);
    if (seconds < 60) return `${seconds}s ago`;
    const minutes = Math.floor(seconds / 60);
    if (minutes < 60) return `${minutes}m ago`;
    const hours = Math.floor(minutes / 60);
    if (hours < 24) return `${hours}h ago`;
    const days = Math.floor(hours / 24);
    return `${days}d ago`;
}

function showToast(message, type = 'info') {
    // Create toast notification
    const toast = document.createElement('div');
    const colors = {
        success: 'bg-green-900/80 border-green-700 text-green-200',
        error: 'bg-red-900/80 border-red-700 text-red-200',
        info: 'bg-blue-900/80 border-blue-700 text-blue-200',
        warning: 'bg-yellow-900/80 border-yellow-700 text-yellow-200',
    };

    toast.className = `fixed bottom-4 right-4 z-50 px-4 py-3 rounded-xl border backdrop-blur-sm text-sm font-medium animate-slide-up ${colors[type] || colors.info}`;
    toast.textContent = message;
    document.body.appendChild(toast);

    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transition = 'opacity 0.3s';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

// ============================================
// Initialize Dashboard
// ============================================
function initDashboard() {
    // Init weekly chart
    initWeeklyChart();

    // Initial data load
    refreshStats();
    refreshAlerts();
    refreshCameraStatus();

    // Set up intervals for real-time refresh (every 3 seconds)
    IntelliCrime.intervals.stats = setInterval(refreshStats, IntelliCrime.refreshInterval);
    IntelliCrime.intervals.alerts = setInterval(refreshAlerts, IntelliCrime.refreshInterval);
    IntelliCrime.intervals.camera = setInterval(refreshCameraStatus, IntelliCrime.refreshInterval);
}

// Auto-init when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    // Only init on dashboard pages (pages with nav)
    if (document.querySelector('nav')) {
        initDashboard();
    }

    // Init AOS animations
    if (typeof AOS !== 'undefined') {
        AOS.init({ duration: 600, once: true, offset: 50 });
    }
});
