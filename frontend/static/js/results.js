/**
 * Smart Parking Guidance Results Script (Phase 1.4.3 Results Page UI Improvement)
 * Reads prediction result payload, populates SQLite statistics, renders
 * calibrated parking map overlay, and displays recommended parking slot guidance.
 */

document.addEventListener('DOMContentLoaded', () => {
    const resTotal = document.getElementById('res-total');
    const resAvailable = document.getElementById('res-available');
    const resOccupied = document.getElementById('res-occupied');
    const resReserved = document.getElementById('res-reserved');
    const resPercentage = document.getElementById('res-percentage');
    const recSlotDisplay = document.getElementById('guidance-recommended-slot-display');
    const noDataCard = document.getElementById('no-data-card');
    const syncBanner = document.getElementById('sync-toast-banner');
    const syncText = document.getElementById('sync-toast-text');
    const navBtn = document.getElementById('btn-select-slot-nav');

    const storedData = sessionStorage.getItem('parking_prediction_result');

    if (storedData) {
        try {
            const data = JSON.parse(storedData);
            renderResults(data);
        } catch (e) {
            console.error('Failed to parse prediction results:', e);
            showNoData();
        }
    } else {
        // Fallback: Fetch live database status if no session data stored
        fetchLiveFallback();
    }

    async function renderResults(data) {
        // Render Calibrated Parking Map Overlay on results page first to get merged state
        if (typeof loadParkingMap === 'function') {
            await loadParkingMap(1, 'results-map-overlay');
        }

        // Compute exact counts from local merged state (single source of truth)
        const slotsMap = (window.ParkingMapState && window.ParkingMapState.slots) ? window.ParkingMapState.slots : {};
        let totalCount = Object.keys(slotsMap).length || data.total_slots || 42;
        let availCount = 0;
        let occCount = 0;
        let resCount = 0;

        Object.values(slotsMap).forEach(status => {
            const s = (status || '').toLowerCase();
            if (s === 'occupied') occCount++;
            else if (s === 'reserved') resCount++;
            else availCount++;
        });

        // Fallback if loadParkingMap returned empty slots map
        if (totalCount === 0) {
            totalCount = data.total_slots || 42;
            availCount = data.available_slots || 0;
            occCount = data.occupied_slots || 0;
            resCount = data.reserved_slots || 0;
        }

        // Validate recommendation eligibility: MUST be AVAILABLE only
        let recSlot = data.recommended_slot || data.recommended_slot_number;
        if (recSlot) {
            const formattedRec = String(recSlot).padStart(2, '0');
            if (slotsMap[formattedRec] && slotsMap[formattedRec] !== 'available') {
                recSlot = null;
            }
        }

        // If recSlot is null or invalid, pick first available slot from merged state
        if (!recSlot && availCount > 0) {
            const availNums = Object.keys(slotsMap)
                .filter(num => slotsMap[num] === 'available')
                .sort((a, b) => parseInt(a, 10) - parseInt(b, 10));
            if (availNums.length > 0) {
                recSlot = availNums[0];
            }
        }

        if (recSlotDisplay) {
            recSlotDisplay.textContent = recSlot ? `Slot #${String(recSlot).padStart(2, '0')}` : 'No Available Slot';
        }

        if (navBtn) {
            navBtn.textContent = "View Parking Map & Select Slot";
            if (recSlot) {
                const formattedRec = String(recSlot).padStart(2, '0');
                navBtn.href = `/parking-map?recommended=${formattedRec}`;
            } else {
                navBtn.href = '/parking-map';
            }
        }

        const occRate = totalCount > 0 ? Math.round((occCount / totalCount) * 100) : 0;

        if (resTotal) resTotal.textContent = totalCount;
        if (resAvailable) resAvailable.textContent = availCount;
        if (resOccupied) resOccupied.textContent = occCount;
        if (resReserved) resReserved.textContent = resCount;
        if (resPercentage) resPercentage.textContent = occRate + '%';

        // Trigger Parking Map Synchronization Toast Notification
        showSyncNotification("⚡ Parking Map Synchronized");
    }

    async function fetchLiveFallback() {
        try {
            const response = await fetch('/api/parking-summary');
            if (!response.ok) {
                showNoData();
                return;
            }
            const summary = await response.json();
            renderResults(summary);
        } catch (err) {
            console.error('Failed to fetch fallback parking summary:', err);
            showNoData();
        }
    }

    function showSyncNotification(msg) {
        if (!syncBanner || !syncText) return;
        syncText.textContent = msg;
        syncBanner.style.display = 'block';

        setTimeout(() => {
            syncBanner.style.opacity = '0';
            setTimeout(() => {
                syncBanner.style.display = 'none';
                syncBanner.style.opacity = '1';
            }, 300);
        }, 3500);
    }

    function showNoData() {
        if (noDataCard) {
            noDataCard.style.display = 'block';
        }
    }
});
