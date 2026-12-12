/**
 * Admin Dashboard & Modules Client Script (Phase 3 Full Implementation)
 * Handles Sidebar, Reservation Management, Reports & Analytics (Chart.js), and System Settings.
 */

let trendChartInstance = null;
let peakHoursChartInstance = null;
let overviewChartInstance = null;

document.addEventListener('DOMContentLoaded', () => {
    initLayoutControls();

    const currentPath = window.location.pathname;

    if (currentPath.includes('/admin/reservations')) {
        initReservationsModule();
    } else if (currentPath.includes('/admin/reports')) {
        initReportsModule();
    } else if (currentPath.includes('/admin/settings')) {
        initSettingsModule();
    } else if (currentPath.includes('/admin/dashboard')) {
        initDashboardOverview();
    }
});

/* =========================================================
   1. Common Layout & Sidebar Controls
   ========================================================= */
function initLayoutControls() {
    const sidebarToggle = document.getElementById('sidebar-toggle');
    const sidebar = document.getElementById('admin-sidebar');
    const logoutBtn = document.getElementById('btn-logout');

    if (sidebarToggle && sidebar) {
        sidebarToggle.addEventListener('click', () => {
            sidebar.classList.toggle('open');
        });
    }

    if (logoutBtn) {
        logoutBtn.addEventListener('click', () => {
            localStorage.removeItem('admin_token');
            localStorage.removeItem('admin_token_type');
            window.location.href = '/admin/login';
        });
    }
}

/* =========================================================
   2. Reservation Management Module
   ========================================================= */
function initReservationsModule() {
    const searchInput = document.getElementById('res-search-input');
    const statusFilter = document.getElementById('res-status-filter');
    const sortSelect = document.getElementById('res-sort-select');
    const refreshBtn = document.getElementById('btn-refresh-reservations');

    const modalOverlay = document.getElementById('reservation-modal');
    const modalCloseBtn = document.getElementById('modal-res-close');
    const modalFooterCloseBtn = document.getElementById('modal-btn-close');

    loadReservations();

    if (searchInput) {
        let debounceTimer;
        searchInput.addEventListener('input', () => {
            clearTimeout(debounceTimer);
            debounceTimer = setTimeout(() => loadReservations(), 300);
        });
    }

    if (statusFilter) {
        statusFilter.addEventListener('change', () => loadReservations());
    }

    if (sortSelect) {
        sortSelect.addEventListener('change', () => loadReservations());
    }

    if (refreshBtn) {
        refreshBtn.addEventListener('click', () => loadReservations());
    }

    const closeModalFunc = () => {
        if (modalOverlay) modalOverlay.classList.remove('open');
    };

    if (modalCloseBtn) modalCloseBtn.addEventListener('click', closeModalFunc);
    if (modalFooterCloseBtn) modalFooterCloseBtn.addEventListener('click', closeModalFunc);
    if (modalOverlay) {
        modalOverlay.addEventListener('click', (e) => {
            if (e.target === modalOverlay) closeModalFunc();
        });
    }
}

async function loadReservations() {
    const tableBody = document.getElementById('reservations-table-body');
    const countTag = document.getElementById('reservation-count-tag');

    const search = document.getElementById('res-search-input')?.value.trim() || '';
    const status = document.getElementById('res-status-filter')?.value || 'ALL';
    const sortBy = document.getElementById('res-sort-select')?.value || 'created_at';

    if (tableBody) {
        tableBody.innerHTML = `<tr><td colspan="9" class="text-center py-4 text-muted">🔄 Fetching driver reservations...</td></tr>`;
    }

    try {
        const queryParams = new URLSearchParams();
        if (status && status !== 'ALL') queryParams.append('status', status);
        if (search) queryParams.append('search', search);
        if (sortBy) queryParams.append('sort_by', sortBy);

        const response = await fetch(`/api/v1/reservations?${queryParams.toString()}`);
        if (!response.ok) throw new Error('Failed to fetch reservations from API');

        const reservations = await response.json();
        renderReservationsTable(reservations);
        updateReservationMetrics(reservations);
    } catch (err) {
        console.error('Error loading reservations:', err);
        if (tableBody) {
            tableBody.innerHTML = `<tr><td colspan="9" class="text-center py-4 text-red">⚠️ Unable to load reservations dataset.</td></tr>`;
        }
    }
}

function updateReservationMetrics(data) {
    const totalEl = document.getElementById('stat-res-total');
    const confirmedEl = document.getElementById('stat-res-confirmed');
    const pendingEl = document.getElementById('stat-res-pending');
    const cancelledEl = document.getElementById('stat-res-cancelled');
    const countTag = document.getElementById('reservation-count-tag');

    let total = data.length;
    let activeCount = 0;
    let pendingCount = 0;
    let cancelledCount = 0;

    data.forEach(r => {
        const st = (r.reservation_status || r.status || '').toUpperCase();
        if (st === 'CONFIRMED' || st === 'ACTIVE') activeCount++;
        else if (st === 'PENDING') pendingCount++;
        else if (st === 'CANCELLED' || st === 'EXPIRED' || st === 'COMPLETED') cancelledCount++;
    });

    if (totalEl) totalEl.innerText = total;
    if (confirmedEl) confirmedEl.innerText = activeCount;
    if (pendingEl) pendingEl.innerText = pendingCount;
    if (cancelledEl) cancelledEl.innerText = cancelledCount;
    if (countTag) countTag.innerText = `Showing ${total} reservation record(s)`;
}

function renderReservationsTable(data) {
    const tableBody = document.getElementById('reservations-table-body');
    if (!tableBody) return;

    if (!data || data.length === 0) {
        tableBody.innerHTML = `<tr><td colspan="9" class="text-center py-4 text-muted">No reservations matching current criteria.</td></tr>`;
        return;
    }

    let rowsHtml = '';
    data.forEach(r => {
        const statusStr = (r.reservation_status || r.status || 'ACTIVE').toUpperCase();
        let badgeStyle = 'background: rgba(37, 99, 235, 0.2); color: #60a5fa; border: 1px solid #3b82f6;';
        if (statusStr === 'CONFIRMED' || statusStr === 'ACTIVE') {
            badgeStyle = 'background: rgba(37, 99, 235, 0.2); color: #60a5fa; border: 1px solid #3b82f6;';
        } else if (statusStr === 'PENDING') {
            badgeStyle = 'background: rgba(245, 158, 11, 0.2); color: #fbbf24; border: 1px solid #f59e0b;';
        } else if (statusStr === 'COMPLETED') {
            badgeStyle = 'background: rgba(34, 197, 94, 0.2); color: #4ade80; border: 1px solid #22c55e;';
        } else if (statusStr === 'CANCELLED' || statusStr === 'EXPIRED') {
            badgeStyle = 'background: rgba(239, 68, 68, 0.2); color: #f87171; border: 1px solid #ef4444;';
        }

        const bookingTime = formatDate(r.created_at || r.reservation_date);
        const arrTime = formatDate(r.reservation_start_time || r.start_time || r.created_at);
        const exTime = formatDate(r.expiry_time || r.exit_time || '-');
        const slotNum = r.slot_number || r.slot_id || (r.parking_slot ? r.parking_slot.slot_number : 'N/A');
        const formattedSlot = slotNum ? `Slot #${String(slotNum).padStart(2, '0')}` : 'N/A';
        const targetId = r.reservation_id || r.id;

        let actionBtns = `
            <button class="btn btn-sm" onclick="viewReservationDetails('${targetId}')" style="background: rgba(59, 130, 246, 0.2); color: #60a5fa; border: 1px solid #3b82f6; padding: 0.3rem 0.6rem; border-radius: 4px; font-size: 0.8rem; cursor: pointer;">Details</button>
        `;

        if (statusStr === 'CONFIRMED' || statusStr === 'ACTIVE' || statusStr === 'PENDING') {
            actionBtns += `
                <button class="btn btn-sm" onclick="cancelReservation('${targetId}')" style="background: rgba(239, 68, 68, 0.2); color: #f87171; border: 1px solid #ef4444; padding: 0.3rem 0.6rem; border-radius: 4px; font-size: 0.8rem; cursor: pointer;">Cancel</button>
            `;
        }

        rowsHtml += `
            <tr>
                <td style="font-weight: 700; font-family: monospace;">${targetId}</td>
                <td>${r.driver_name || r.user_name || 'Guest Driver'}</td>
                <td><code style="background: rgba(255,255,255,0.05); padding: 0.2rem 0.4rem; border-radius: 4px;">${r.vehicle_number || 'N/A'}</code></td>
                <td><span class="badge" style="background: rgba(96, 165, 250, 0.15); color: #60a5fa; border: 1px solid rgba(96, 165, 250, 0.4);">${formattedSlot}</span></td>
                <td>${bookingTime}</td>
                <td>${arrTime}</td>
                <td>${exTime}</td>
                <td><span class="badge" style="${badgeStyle}">${statusStr}</span></td>
                <td><div style="display: flex; gap: 0.3rem;">${actionBtns}</div></td>
            </tr>
        `;
    });

    tableBody.innerHTML = rowsHtml;
}

async function cancelReservation(reservationId) {
    if (!confirm(`Are you sure you want to cancel reservation ${reservationId}?`)) return;
    try {
        let response = await fetch(`/api/v1/reservations/${reservationId}/cancel`, { method: 'PUT' });
        if (!response.ok) {
            response = await fetch(`/api/v1/reservations/${reservationId}/cancel`, { method: 'POST' });
        }
        if (response.ok) {
            loadReservations();
        } else {
            alert('Failed to cancel reservation.');
        }
    } catch (err) {
        console.error('Cancel reservation failed:', err);
    }
}

async function viewReservationDetails(reservationId) {
    const modalOverlay = document.getElementById('reservation-modal');
    const modalBody = document.getElementById('modal-res-body');
    const modalTitle = document.getElementById('modal-res-title');

    if (!modalOverlay || !modalBody) return;

    modalTitle.innerText = `Reservation Details - ${reservationId}`;
    modalBody.innerHTML = `<p class="text-center py-3 text-muted">Loading reservation specifications...</p>`;
    modalOverlay.classList.add('open');

    try {
        const response = await fetch(`/api/v1/reservations/${reservationId}`);
        if (!response.ok) throw new Error('Could not fetch reservation details');

        const r = await response.json();
        const resCode = r.reservation_id || `RES-${r.id}`;
        const driverName = r.driver_name || r.user_name || 'Guest Driver';
        const vehNum = r.vehicle_number || 'N/A';
        const phone = r.phone_number || 'N/A';
        const slotNum = r.slot_number || r.slot_id || (r.parking_slot ? r.parking_slot.slot_number : 'N/A');
        const formattedSlot = slotNum ? `Slot #${String(slotNum).padStart(2, '0')}` : 'N/A';
        const statusStr = (r.reservation_status || r.status || 'ACTIVE').toUpperCase();

        let activeAlert = '';
        if (statusStr === 'ACTIVE' || statusStr === 'CONFIRMED') {
            activeAlert = `
                <div style="background: rgba(251, 191, 36, 0.15); border: 1px solid #fbbf24; border-radius: 6px; padding: 0.6rem 0.8rem; margin-bottom: 1rem; color: #fbbf24; font-size: 0.85rem; font-weight: 600;">
                    ⚠️ Active Reservation: Slot #${String(slotNum).padStart(2, '0')} is currently RESERVED for this driver.
                </div>
            `;
        }

        modalBody.innerHTML = `
            ${activeAlert}
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; font-size: 0.9rem;">
                <div><strong>Reservation Code:</strong> <span style="font-family: monospace;">${resCode}</span></div>
                <div><strong>Current Status:</strong> <span class="badge badge-yellow">${statusStr}</span></div>
                <div><strong>Driver Name:</strong> ${driverName}</div>
                <div><strong>Vehicle Number:</strong> ${vehNum}</div>
                <div><strong>Phone Contact:</strong> ${phone}</div>
                <div><strong>Assigned Slot:</strong> <span class="badge badge-blue">${formattedSlot}</span></div>
                <div><strong>Zone:</strong> Zone A - Main Lot</div>
                <div><strong>Booking Date:</strong> ${formatDate(r.reservation_date || r.created_at)}</div>
                <div><strong>Arrival Time:</strong> ${formatDate(r.reservation_start_time || r.start_time)}</div>
            </div>
        `;
    } catch (err) {
        modalBody.innerHTML = `<p class="text-red py-3">Failed to load reservation details.</p>`;
    }
}

/* =========================================================
   3. Reports & Analytics Module (Chart.js)
   ========================================================= */
let statusChartInstance = null;
let resDistributionChartInstance = null;

function initReportsModule() {
    const periodSelect = document.getElementById('analytics-period-select');
    const exportCsvBtn = document.getElementById('btn-export-csv');
    const exportJsonBtn = document.getElementById('btn-export-json');
    const historyDateFilter = document.getElementById('history-date-filter');
    const historyStatusFilter = document.getElementById('history-status-filter');

    loadReportsSummary();
    loadAnalyticsCharts('daily');
    loadReportsReservationHistory();

    if (periodSelect) {
        periodSelect.addEventListener('change', (e) => {
            loadAnalyticsCharts(e.target.value);
        });
    }

    if (historyDateFilter) {
        historyDateFilter.addEventListener('change', () => loadReportsReservationHistory());
    }

    if (historyStatusFilter) {
        historyStatusFilter.addEventListener('change', () => loadReportsReservationHistory());
    }

    if (exportCsvBtn) {
        exportCsvBtn.addEventListener('click', () => downloadExport('csv'));
    }

    if (exportJsonBtn) {
        exportJsonBtn.addEventListener('click', () => downloadExport('json'));
    }
}

async function loadReportsSummary() {
    try {
        const response = await fetch('/api/v1/reports/stats');
        if (!response.ok) {
            console.error(`Reports stats API error: HTTP ${response.status}`);
            return;
        }

        const stats = await response.json();

        const totalSlotsEl = document.getElementById('stat-total-slots');
        const availSlotsEl = document.getElementById('stat-available-slots');
        const occSlotsEl = document.getElementById('stat-occupied-slots');
        const resSlotsEl = document.getElementById('stat-reserved-slots');
        const occPctEl = document.getElementById('stat-occupancy-pct');

        const totalResEl = document.getElementById('stat-total-res');
        const activeResEl = document.getElementById('stat-active-res');
        const compResEl = document.getElementById('stat-completed-res');
        const cancResEl = document.getElementById('stat-cancelled-res');

        const avail = stats.available_slots ?? 0;
        const occ = stats.occupied_slots ?? 0;
        const resv = stats.reserved_slots ?? 0;
        const totalCap = stats.total_slots || 42;
        const pct = stats.overall_occupancy_percentage ?? (totalCap > 0 ? Math.round((occ / totalCap) * 1000) / 10 : 0);

        if (totalSlotsEl) totalSlotsEl.innerText = totalCap;
        if (availSlotsEl) availSlotsEl.innerText = avail;
        if (occSlotsEl) occSlotsEl.innerText = occ;
        if (resSlotsEl) resSlotsEl.innerText = resv;
        if (occPctEl) occPctEl.innerText = `${pct}%`;

        if (totalResEl) totalResEl.innerText = stats.total_reservations ?? 0;
        if (activeResEl) activeResEl.innerText = stats.active_reservations ?? resv;
        if (compResEl) compResEl.innerText = stats.completed_reservations ?? 0;
        if (cancResEl) cancResEl.innerText = stats.cancelled_reservations ?? 0;
    } catch (err) {
        console.error('Error fetching reports summary:', err);
    }
}

async function loadAnalyticsCharts(period = 'daily') {
    try {
        const response = await fetch(`/api/v1/reports/analytics?period=${period}`);
        if (!response.ok) {
            console.error(`Analytics API returned HTTP ${response.status}`);
            showAnalyticsErrorState();
            return;
        }

        const data = await response.json();

        try { renderTrendChart(data); } catch (e) { console.error('Trend chart error:', e); }
        try { renderPeriodStatsTable(data.period_stats); } catch (e) { console.error('Period stats error:', e); }
        try { renderDistributionCharts(data.status_distribution, data.reservation_distribution); } catch (e) { console.error('Distribution charts error:', e); }
        try { renderSlotUsageTable(data.slot_usage); } catch (e) { console.error('Slot usage table error:', e); }

    } catch (err) {
        console.error('Error loading analytics chart dataset:', err);
        showAnalyticsErrorState();
    }
}

function showAnalyticsErrorState() {
    const usageBody = document.getElementById('slot-usage-table-body');
    const periodBody = document.getElementById('period-stats-table-body');

    if (usageBody) usageBody.innerHTML = `<tr><td colspan="2" class="text-center py-3 text-red">Unable to load slot usage data from server.</td></tr>`;
    if (periodBody) periodBody.innerHTML = `<tr><td colspan="5" class="text-center py-3 text-red">Unable to load period summary statistics.</td></tr>`;
}

function renderTrendChart(data) {
    const ctx = document.getElementById('occupancyTrendChart');
    if (!ctx) return;

    if (trendChartInstance) {
        trendChartInstance.destroy();
    }

    const hasData = data && Array.isArray(data.trend_labels) && data.trend_labels.length > 0;
    if (!hasData) {
        const container = ctx.parentElement;
        if (container) {
            container.innerHTML = `<div class="flex-center text-muted py-5" style="height: 100%; font-weight: 600;">No historical occupancy data available</div>`;
        }
        return;
    }

    trendChartInstance = new Chart(ctx, {
        type: 'line',
        data: {
            labels: data.trend_labels,
            datasets: [
                {
                    label: 'Occupied Slots',
                    data: data.occupied_trend || [],
                    borderColor: '#f87171',
                    backgroundColor: 'rgba(248, 113, 113, 0.15)',
                    fill: true,
                    tension: 0.3
                },
                {
                    label: 'Available Slots',
                    data: data.available_trend || [],
                    borderColor: '#60a5fa',
                    backgroundColor: 'rgba(96, 165, 250, 0.15)',
                    fill: true,
                    tension: 0.3
                },
                {
                    label: 'Reservations Count',
                    data: data.reservation_trend || [],
                    borderColor: '#34d399',
                    borderDash: [5, 5],
                    fill: false,
                    tension: 0.3
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { labels: { color: '#94a3b8' } }
            },
            scales: {
                x: { ticks: { color: '#94a3b8' }, grid: { color: '#334155' } },
                y: { ticks: { color: '#94a3b8' }, grid: { color: '#334155' }, beginAtZero: true }
            }
        }
    });
}

function renderDistributionCharts(statusDist, resDist) {
    const statusCtx = document.getElementById('statusDistributionChart');
    const resCtx = document.getElementById('reservationDistributionChart');

    if (statusCtx && statusDist) {
        if (statusChartInstance) statusChartInstance.destroy();
        statusChartInstance = new Chart(statusCtx, {
            type: 'doughnut',
            data: {
                labels: ['Available', 'Occupied', 'Reserved'],
                datasets: [{
                    data: [statusDist.available || 0, statusDist.occupied || 0, statusDist.reserved || 0],
                    backgroundColor: ['#60a5fa', '#f87171', '#fbbf24'],
                    borderWidth: 0
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { labels: { color: '#94a3b8', font: { size: 10 } } } }
            }
        });
    }

    if (resCtx && resDist) {
        if (resDistributionChartInstance) resDistributionChartInstance.destroy();
        resDistributionChartInstance = new Chart(resCtx, {
            type: 'doughnut',
            data: {
                labels: ['Active', 'Completed', 'Cancelled'],
                datasets: [{
                    data: [resDist.active || 0, resDist.completed || 0, resDist.cancelled || 0],
                    backgroundColor: ['#60a5fa', '#34d399', '#f87171'],
                    borderWidth: 0
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { labels: { color: '#94a3b8', font: { size: 10 } } } }
            }
        });
    }
}

function renderSlotUsageTable(slotUsage) {
    const tbody = document.getElementById('slot-usage-table-body');
    if (!tbody) return;

    if (!Array.isArray(slotUsage) || slotUsage.length === 0) {
        tbody.innerHTML = `<tr><td colspan="2" class="text-center py-3 text-muted">No reservation history available</td></tr>`;
        return;
    }

    tbody.innerHTML = slotUsage.map(s => `
        <tr>
            <td><span class="badge" style="background: rgba(96, 165, 250, 0.15); color: #60a5fa; border: 1px solid rgba(96, 165, 250, 0.4);">${s.slot_number}</span></td>
            <td><strong style="color: #fbbf24;">${s.reservation_count}</strong> reservation(s)</td>
        </tr>
    `).join('');
}

function renderPeriodStatsTable(periodStats) {
    const tbody = document.getElementById('period-stats-table-body');
    if (!tbody) return;

    if (!Array.isArray(periodStats) || periodStats.length === 0) {
        tbody.innerHTML = `<tr><td colspan="5" class="text-center py-3 text-muted">Historical period statistics unavailable</td></tr>`;
        return;
    }

    tbody.innerHTML = periodStats.map(s => `
        <tr>
            <td><strong>${s.period}</strong></td>
            <td style="color: #f87171; font-weight: 600;">${s.avg_occupied}</td>
            <td style="color: #60a5fa; font-weight: 600;">${s.avg_available}</td>
            <td>${s.total_reservations}</td>
            <td><span class="badge badge-green">${s.occupancy_rate}</span></td>
        </tr>
    `).join('');
}

async function loadReportsReservationHistory() {
    const tbody = document.getElementById('reports-history-table-body');
    if (!tbody) return;

    const dateFilter = document.getElementById('history-date-filter')?.value || 'ALL';
    const statusFilter = document.getElementById('history-status-filter')?.value || 'ALL';

    try {
        const queryParams = new URLSearchParams();
        if (statusFilter && statusFilter !== 'ALL') queryParams.append('status', statusFilter);

        const response = await fetch(`/api/v1/reservations?${queryParams.toString()}`);
        if (!response.ok) throw new Error('Failed to load reservations history');

        let list = await response.json();

        if (dateFilter !== 'ALL' && Array.isArray(list)) {
            const now = new Date();
            list = list.filter(r => {
                const created = new Date(r.created_at || r.reservation_date);
                if (isNaN(created.getTime())) return true;

                const diffDays = (now - created) / (1000 * 60 * 60 * 24);
                if (dateFilter === 'TODAY') return diffDays <= 1;
                if (dateFilter === '7DAYS') return diffDays <= 7;
                if (dateFilter === '30DAYS') return diffDays <= 30;
                return true;
            });
        }

        if (!list || list.length === 0) {
            tbody.innerHTML = `<tr><td colspan="6" class="text-center py-3 text-muted">No historical reservations match the selected date/status filters.</td></tr>`;
            return;
        }

        tbody.innerHTML = list.map(r => {
            const resId = r.reservation_id || `RES-${r.id}`;
            const slotNum = r.slot_number || r.slot_id || (r.parking_slot ? r.parking_slot.slot_number : 'N/A');
            const formattedSlot = slotNum ? `Slot #${String(slotNum).padStart(2, '0')}` : 'N/A';
            const name = r.driver_name || r.user_name || 'Guest Driver';
            const vehicle = r.vehicle_number || 'N/A';
            const bookingTime = formatDate(r.created_at || r.reservation_date);
            const statusStr = (r.reservation_status || r.status || 'ACTIVE').toUpperCase();

            let badgeStyle = 'background: rgba(37, 99, 235, 0.2); color: #60a5fa; border: 1px solid #3b82f6;';
            if (statusStr === 'CONFIRMED' || statusStr === 'ACTIVE') {
                badgeStyle = 'background: rgba(37, 99, 235, 0.2); color: #60a5fa; border: 1px solid #3b82f6;';
            } else if (statusStr === 'COMPLETED') {
                badgeStyle = 'background: rgba(34, 197, 94, 0.2); color: #4ade80; border: 1px solid #22c55e;';
            } else if (statusStr === 'CANCELLED' || statusStr === 'EXPIRED') {
                badgeStyle = 'background: rgba(239, 68, 68, 0.2); color: #f87171; border: 1px solid #ef4444;';
            }

            return `
                <tr>
                    <td style="font-weight: 700; font-family: monospace;">${resId}</td>
                    <td><span class="badge" style="background: rgba(96, 165, 250, 0.15); color: #60a5fa; border: 1px solid rgba(96, 165, 250, 0.4);">${formattedSlot}</span></td>
                    <td>${name}</td>
                    <td><code style="background: rgba(255,255,255,0.05); padding: 0.2rem 0.4rem; border-radius: 4px;">${vehicle}</code></td>
                    <td>${bookingTime}</td>
                    <td><span class="badge" style="${badgeStyle}">${statusStr}</span></td>
                </tr>
            `;
        }).join('');

    } catch (err) {
        console.error('Error loading reservation history table:', err);
        tbody.innerHTML = `<tr><td colspan="6" class="text-center py-3 text-red">Failed to load reservation history records.</td></tr>`;
    }
}

function downloadExport(format = 'csv') {
    window.location.href = `/api/v1/reports/export?format=${format}`;
}

/* =========================================================
   4. System Settings Module
   ========================================================= */
function initSettingsModule() {
    const settingsForm = document.getElementById('settings-form');
    const confInput = document.getElementById('setting-confidence');
    const confTag = document.getElementById('conf-value-tag');
    const resetBtn = document.getElementById('btn-reset-settings');

    loadSystemSettings();

    if (confInput && confTag) {
        confInput.addEventListener('input', (e) => {
            confTag.innerText = e.target.value;
        });
    }

    if (settingsForm) {
        settingsForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            await saveSystemSettings();
        });
    }

    if (resetBtn) {
        resetBtn.addEventListener('click', async () => {
            if (confirm('Are you sure you want to reset all system settings to original defaults?')) {
                await resetSystemSettings();
            }
        });
    }
}

async function loadSystemSettings() {
    try {
        const response = await fetch('/api/v1/settings');
        if (!response.ok) return;

        const config = await response.json();

        const yoloPath = document.getElementById('setting-yolo-path');
        const confInput = document.getElementById('setting-confidence');
        const confTag = document.getElementById('conf-value-tag');
        const intervalInput = document.getElementById('setting-interval');
        const strategySelect = document.getElementById('setting-strategy');

        const capacityInput = document.getElementById('setting-capacity');
        const resEnabledSelect = document.getElementById('setting-res-enabled');
        const maxDurInput = document.getElementById('setting-max-duration');
        const timeoutInput = document.getElementById('setting-timeout');
        const themeSelect = document.getElementById('setting-theme');
        const lastUpdatedTag = document.getElementById('setting-last-updated');

        if (yoloPath) yoloPath.value = config.yolo_model_path || 'Models/best_v1.pt';
        if (confInput) confInput.value = config.confidence_threshold ?? 0.25;
        if (confTag) confTag.innerText = config.confidence_threshold ?? 0.25;
        if (intervalInput) intervalInput.value = config.inference_interval ?? 5;
        if (strategySelect) strategySelect.value = config.recommendation_strategy || 'nearest';

        if (capacityInput) capacityInput.value = 42;
        if (resEnabledSelect) resEnabledSelect.value = (config.reservation_enabled ?? true) ? 'true' : 'false';
        if (maxDurInput) maxDurInput.value = config.max_reservation_duration ?? 120;
        if (timeoutInput) timeoutInput.value = config.reservation_timeout ?? 15;
        if (themeSelect) themeSelect.value = config.system_theme || 'dark';

        if (lastUpdatedTag) {
            lastUpdatedTag.innerText = config.updated_at || 'Just Now';
        }

    } catch (err) {
        console.error('Error fetching system settings:', err);
    }
}

async function saveSystemSettings() {
    const saveBtn = document.getElementById('btn-save-settings');
    const alertBox = document.getElementById('settings-alert');

    if (saveBtn) {
        saveBtn.disabled = true;
        saveBtn.innerText = '💾 Saving...';
    }

    if (alertBox) {
        alertBox.style.display = 'none';
        alertBox.className = 'alert-box mb-4';
    }

    const payload = {
        yolo_model_path: document.getElementById('setting-yolo-path')?.value.trim(),
        confidence_threshold: parseFloat(document.getElementById('setting-confidence')?.value),
        inference_interval: parseInt(document.getElementById('setting-interval')?.value, 10),
        parking_capacity: 42,
        max_reservation_duration: parseInt(document.getElementById('setting-max-duration')?.value, 10),
        reservation_timeout: parseInt(document.getElementById('setting-timeout')?.value, 10),
        recommendation_strategy: document.getElementById('setting-strategy')?.value || 'nearest',
        reservation_enabled: document.getElementById('setting-res-enabled')?.value === 'true',
        system_theme: document.getElementById('setting-theme')?.value || 'dark'
    };

    try {
        const response = await fetch('/api/v1/settings', {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        if (response.ok) {
            const updated = await response.json();
            if (alertBox) {
                alertBox.innerText = '✅ Settings saved successfully into database.';
                alertBox.className = 'alert-box alert-success mb-4';
                alertBox.style.display = 'block';
            }
            const lastUpdatedTag = document.getElementById('setting-last-updated');
            if (lastUpdatedTag && updated.updated_at) {
                lastUpdatedTag.innerText = updated.updated_at;
            }
        } else {
            const errData = await response.json().catch(() => ({}));
            const detailMsg = errData.detail ? (Array.isArray(errData.detail) ? errData.detail.map(d => d.msg).join(', ') : errData.detail) : 'Validation error';
            throw new Error(detailMsg);
        }
    } catch (err) {
        console.error('Save settings error:', err);
        if (alertBox) {
            alertBox.innerText = `❌ Failed to save settings: ${err.message || 'Server error'}`;
            alertBox.className = 'alert-box alert-error mb-4';
            alertBox.style.display = 'block';
        }
    } finally {
        if (saveBtn) {
            saveBtn.disabled = false;
            saveBtn.innerText = '💾 Save Configuration Settings';
        }
    }
}

async function resetSystemSettings() {
    const alertBox = document.getElementById('settings-alert');
    try {
        const response = await fetch('/api/v1/settings/reset', { method: 'POST' });
        if (response.ok) {
            await loadSystemSettings();
            if (alertBox) {
                alertBox.innerText = '🔄 Settings successfully reset to factory defaults.';
                alertBox.className = 'alert-box alert-success mb-4';
                alertBox.style.display = 'block';
            }
        } else {
            throw new Error('Failed to reset settings');
        }
    } catch (err) {
        console.error('Reset settings error:', err);
        if (alertBox) {
            alertBox.innerText = '❌ Failed to reset system settings.';
            alertBox.className = 'alert-box alert-error mb-4';
            alertBox.style.display = 'block';
        }
    }
}

/* =========================================================
   5. Overview Dashboard Integration
   ========================================================= */
async function initDashboardOverview() {
    try {
        const [statsRes, recRes, resRes, analyticsRes] = await Promise.allSettled([
            fetch('/api/v1/reports/stats'),
            fetch('/api/parking-recommendation?strategy=nearest'),
            fetch('/api/v1/reservations?limit=5&sort_by=created_at'),
            fetch('/api/v1/reports/analytics?period=daily')
        ]);

        // 1. Process Overall Stats & Metrics
        if (statsRes.status === 'fulfilled' && statsRes.value.ok) {
            const stats = await statsRes.value.json();

            const totalCap = document.getElementById('dash-total-capacity');
            const availSlots = document.getElementById('dash-available-slots');
            const occSlots = document.getElementById('dash-occupied-slots');
            const resSlots = document.getElementById('dash-reserved-slots');
            const utilRate = document.getElementById('dash-utilization-rate');
            const statusBadge = document.getElementById('dash-overall-status');

            const activeResEl = document.getElementById('dash-res-active');
            const completedResEl = document.getElementById('dash-res-completed');
            const cancelledResEl = document.getElementById('dash-res-cancelled');
            const totalResEl = document.getElementById('dash-res-total');

            const availCount = stats.available_slots ?? 0;
            const occCount = stats.occupied_slots ?? 0;
            const resCount = stats.reserved_slots ?? 0;
            const totalCount = stats.total_slots || 42;
            const percentage = stats.overall_occupancy_percentage ?? (totalCount > 0 ? Math.round((occCount / totalCount) * 1000) / 10 : 0);

            if (totalCap) totalCap.innerText = totalCount;
            if (availSlots) availSlots.innerText = availCount;
            if (occSlots) occSlots.innerText = occCount;
            if (resSlots) resSlots.innerText = resCount;
            if (utilRate) utilRate.innerText = `${percentage}%`;

            if (statusBadge) {
                if (availCount > 5) {
                    statusBadge.textContent = 'PARKING AVAILABLE';
                    statusBadge.className = 'badge badge-green';
                } else if (availCount > 0) {
                    statusBadge.textContent = 'LIMITED AVAILABILITY';
                    statusBadge.className = 'badge badge-yellow';
                } else {
                    statusBadge.textContent = 'PARKING FULL';
                    statusBadge.className = 'badge badge-red';
                }
            }

            if (activeResEl) activeResEl.innerText = stats.active_reservations ?? resCount;
            if (completedResEl) completedResEl.innerText = stats.completed_reservations ?? 0;
            if (cancelledResEl) cancelledResEl.innerText = stats.cancelled_reservations ?? 0;
            if (totalResEl) totalResEl.innerText = stats.total_reservations ?? 0;
        }

        // 2. Process Smart Parking Recommendation
        if (recRes.status === 'fulfilled' && recRes.value.ok) {
            const rec = await recRes.value.json();
            const recSlotEl = document.getElementById('dash-recommended-slot');
            const recStratEl = document.getElementById('dash-recommendation-strategy');

            const recNum = rec.recommended_slot_number;
            if (recSlotEl) {
                recSlotEl.textContent = recNum ? `Slot #${String(recNum).padStart(2, '0')}` : 'No Available Slot';
            }
            if (recStratEl) {
                recStratEl.textContent = (rec.strategy_used || 'NEAREST').toUpperCase();
            }
        }

        // 3. Process Recent Reservations List
        if (resRes.status === 'fulfilled' && resRes.value.ok) {
            const reservations = await resRes.value.json();
            renderRecentReservations(reservations);
        }

        // 4. Process Analytics Trend Chart
        if (analyticsRes.status === 'fulfilled' && analyticsRes.value.ok) {
            const analytics = await analyticsRes.value.json();
            renderOverviewChart(analytics);
        }

    } catch (err) {
        console.error('Error initializing overview dashboard metrics:', err);
    }
}

function renderRecentReservations(reservations) {
    const tableBody = document.getElementById('dash-recent-reservations-body');
    if (!tableBody) return;

    if (!Array.isArray(reservations) || reservations.length === 0) {
        tableBody.innerHTML = `<tr><td colspan="5" class="text-center py-3 text-muted">No recent reservations found.</td></tr>`;
        return;
    }

    const recent = reservations.slice(0, 5);
    tableBody.innerHTML = recent.map(r => {
        const resId = r.reservation_id || `RES-${r.id}`;
        const name = r.driver_name || r.user_name || 'N/A';
        const rawSlot = r.slot_number || r.slot_id || (r.parking_slot ? r.parking_slot.slot_number : null);
        const slot = rawSlot ? `Slot #${String(rawSlot).padStart(2, '0')}` : 'N/A';
        const vehicle = r.vehicle_number || 'N/A';
        const status = (r.reservation_status || r.status || 'ACTIVE').toUpperCase();

        let badgeStyle = 'background: rgba(37, 99, 235, 0.2); color: #60a5fa; border: 1px solid #3b82f6;';
        if (status === 'CONFIRMED' || status === 'ACTIVE') {
            badgeStyle = 'background: rgba(37, 99, 235, 0.2); color: #60a5fa; border: 1px solid #3b82f6;';
        } else if (status === 'PENDING') {
            badgeStyle = 'background: rgba(245, 158, 11, 0.2); color: #fbbf24; border: 1px solid #f59e0b;';
        } else if (status === 'COMPLETED') {
            badgeStyle = 'background: rgba(34, 197, 94, 0.2); color: #4ade80; border: 1px solid #22c55e;';
        } else if (status === 'CANCELLED' || status === 'EXPIRED') {
            badgeStyle = 'background: rgba(239, 68, 68, 0.2); color: #f87171; border: 1px solid #ef4444;';
        }

        return `
            <tr>
                <td style="font-weight: 600; font-family: monospace;">${resId}</td>
                <td>${name}</td>
                <td><span class="badge" style="background: rgba(96, 165, 250, 0.15); color: #60a5fa; border: 1px solid rgba(96, 165, 250, 0.4);">${slot}</span></td>
                <td>${vehicle}</td>
                <td><span class="badge" style="${badgeStyle}">${status}</span></td>
            </tr>
        `;
    }).join('');
}

function renderOverviewChart(analytics) {
    const ctx = document.getElementById('overviewTrendChart');
    if (!ctx || !analytics) return;

    if (overviewChartInstance) overviewChartInstance.destroy();
    overviewChartInstance = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: analytics.trend_labels || [],
            datasets: [
                {
                    label: 'Occupied',
                    data: analytics.occupied_trend || [],
                    backgroundColor: 'rgba(248, 113, 113, 0.7)',
                    borderRadius: 4
                },
                {
                    label: 'Available',
                    data: analytics.available_trend || [],
                    backgroundColor: 'rgba(96, 165, 250, 0.7)',
                    borderRadius: 4
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { labels: { color: '#94a3b8' } } },
            scales: {
                x: { ticks: { color: '#94a3b8' }, grid: { display: false } },
                y: { ticks: { color: '#94a3b8' }, grid: { color: '#334155' }, beginAtZero: true }
            }
        }
    });
}

/* =========================================================
   Helper Utilities
   ========================================================= */
function formatDate(dateStr) {
    if (!dateStr) return 'N/A';
    try {
        const d = new Date(dateStr);
        if (isNaN(d.getTime())) return dateStr;
        return d.toLocaleString('en-US', {
            month: 'short',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        });
    } catch (e) {
        return dateStr;
    }
}
