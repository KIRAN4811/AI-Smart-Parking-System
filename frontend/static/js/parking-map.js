/**
 * Fixed Parking Map Module (50 Slots Live REST API Integration)
 * Connects directly to FastAPI SQLite Database layer.
 * 
 * Endpoints consumed:
 * - GET /api/parking-slots
 * - GET /api/parking-summary
 * - PUT /api/parking-slots/{slot_number}
 */

window.ParkingMapState = {
    slots: {},
    totalSlots: 42,
    currentZoneId: 1,
    selectedSlot: null
};

// Initializer on DOM Load
document.addEventListener('DOMContentLoaded', () => {
    setupVehicleNumberInputEnforcer();
    setupMobileNumberInputEnforcer();
    if (document.getElementById('fixed-map-overlay')) {
        loadParkingZoneList();
        loadParkingMap(1, 'fixed-map-overlay');
    } else if (document.getElementById('results-map-overlay')) {
        loadParkingMap(1, 'results-map-overlay');
    }
});

/**
 * Loads available parking zones from GET /api/zones and populates zone selector.
 */
async function loadParkingZoneList() {
    try {
        const response = await fetch('/api/zones');
        if (!response.ok) return;

        const zones = await response.json();
        const selectEl = document.getElementById('parking-zone-select');
        if (!selectEl || !Array.isArray(zones)) return;

        selectEl.innerHTML = '';
        zones.forEach(zone => {
            const opt = document.createElement('option');
            opt.value = zone.id;
            opt.textContent = `${zone.name} (${zone.camera_id})`;
            selectEl.appendChild(opt);
        });

        selectEl.value = window.ParkingMapState.currentZoneId;
    } catch (err) {
        console.error("Error loading zone list:", err);
    }
}

/**
 * Handles switching active zone selection.
 */
async function switchParkingZone(zoneId) {
    window.ParkingMapState.currentZoneId = parseInt(zoneId, 10);
    await loadParkingMap(zoneId);
}

/**
 * 1. Initializer: loadParkingMap(zoneId)
 * Fetches parking slot definitions and live status values for selected zone.
 */
async function loadParkingMap(zoneId = 1, overlayContainerId = 'fixed-map-overlay') {
    const container = document.getElementById(overlayContainerId);
    if (!container) {
        console.error(`Parking Map Error: Overlay container '#${overlayContainerId}' not found.`);
        return;
    }

    try {
        // Fetch live slot definitions from backend API
        const response = await fetch('/api/parking-slots');
        if (!response.ok) {
            throw new Error(`Failed to fetch slots from server. Status: HTTP ${response.status}`);
        }

        const slotsData = await response.json();
        if (!Array.isArray(slotsData) || slotsData.length === 0) {
            console.warn("No parking slots returned from database.");
            return;
        }

        // Fetch active reservations for current session from backend API (Source of Truth)
        const activeReservedSlots = new Set();
        try {
            const resResponse = await fetch('/api/v1/reservations?status=ACTIVE&current_session_only=true');
            if (resResponse.ok) {
                const reservations = await resResponse.json();
                if (Array.isArray(reservations)) {
                    reservations.forEach(r => {
                        const statusStr = (r.reservation_status || r.status || '').toUpperCase();
                        if (statusStr === 'ACTIVE') {
                            const rawSlot = r.slot_number || r.slot_id || r.parking_slot_id;
                            if (rawSlot !== undefined && rawSlot !== null) {
                                activeReservedSlots.add(String(rawSlot).padStart(2, '0'));
                            }
                        }
                    });
                }
            } else {
                console.warn(`Failed to fetch active reservations: HTTP ${resResponse.status}`);
            }
        } catch (resErr) {
            console.error("Network/API error fetching active reservations:", resErr);
        }

        container.innerHTML = ''; // Clear container

        // Render 50 slots with percentage coordinates
        slotsData.forEach(slot => {
            const slotNum = String(slot.slot_number).padStart(2, '0');
            const backendSlotStatus = (slot.status || 'available').toLowerCase();

            // State merging logic: OCCUPIED > RESERVED > AVAILABLE
            let status = backendSlotStatus;
            if (status !== 'occupied') {
                if (activeReservedSlots.has(slotNum) || backendSlotStatus === 'reserved') {
                    status = 'reserved';
                } else {
                    status = 'available';
                }
            }

            const isSelected = (window.ParkingMapState.selectedSlot === slotNum && status === 'available');

            const el = document.createElement('div');
            el.id = `slot-${slotNum}`;
            el.setAttribute('data-slot-id', slotNum);
            el.className = `slot-overlay status-${status}${isSelected ? ' status-selected' : ''}`;

            // Percentage positioning
            el.style.left = `${slot.x_coordinate}%`;
            el.style.top = `${slot.y_coordinate}%`;
            el.style.width = `${slot.width}%`;
            el.style.height = `${slot.height}%`;

            el.innerHTML = `
                <span class="slot-label">${slotNum}</span>
                <span class="slot-status-dot"></span>
                <div class="slot-tooltip">
                    <div><strong>Slot ID:</strong> #${slotNum}</div>
                    <div><strong>Status:</strong> <span class="tooltip-status-badge ${status}" id="tooltip-badge-${slotNum}">${status.toUpperCase()}</span></div>
                </div>
            `;

            // Live Click Event -> Only AVAILABLE slots trigger reservation flow
            el.addEventListener('click', () => {
                const currentStatus = window.ParkingMapState.slots[slotNum] || 'available';
                if (currentStatus === 'available') {
                    selectSlotForReservation(slotNum);
                }
            });

            container.appendChild(el);
            window.ParkingMapState.slots[slotNum] = status;
        });

        // Update Summary Counters from local merged state and fetch Smart Guidance Recommendation
        updateLegendCountsFromState();
        await loadParkingRecommendation();

    } catch (error) {
        console.error('Error loading parking map data from backend API:', error);
    }
}

/**
 * 2. Live API Update: updateSlotStatusOnServer(slotNumber, status)
 * Sends PUT /api/parking-slots/{slot_number} to persist new slot status in SQLite database.
 */
async function updateSlotStatusOnServer(slotNumber, newStatus) {
    const formattedNum = String(slotNumber).padStart(2, '0');

    try {
        const response = await fetch(`/api/parking-slots/${formattedNum}`, {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ status: newStatus })
        });

        if (!response.ok) {
            throw new Error(`Failed to update slot ${formattedNum}. HTTP ${response.status}`);
        }

        const updatedSlot = await response.json();
        const finalStatus = updatedSlot.status.toLowerCase();

        // Update DOM element visually
        const slotEl = document.getElementById(`slot-${formattedNum}`);
        if (slotEl) {
            slotEl.classList.remove('status-available', 'status-occupied', 'status-recommended');
            slotEl.classList.add(`status-${finalStatus}`);
        }

        // Update Tooltip Badge
        const tooltipBadge = document.getElementById(`tooltip-badge-${formattedNum}`);
        if (tooltipBadge) {
            tooltipBadge.textContent = finalStatus.toUpperCase();
            tooltipBadge.className = `tooltip-status-badge ${finalStatus}`;
        }

        // Update Global State
        window.ParkingMapState.slots[formattedNum] = finalStatus;

        // Refresh Summary Counters & Recommendation
        updateLegendCountsFromState();
        await loadParkingRecommendation();

    } catch (error) {
        console.error(`Error updating slot ${formattedNum}:`, error);
    }
}

/**
 * 3. Fetch Summary Counters from GET /api/parking-summary
 */
async function refreshParkingSummary() {
    try {
        const response = await fetch('/api/parking-summary');
        if (!response.ok) return;

        const summary = await response.json();

        const availEl = document.getElementById('map-available-count');
        const occEl = document.getElementById('map-occupied-count');
        const totalEl = document.getElementById('map-total-count');

        if (availEl) availEl.textContent = summary.available_slots;
        if (occEl) occEl.textContent = summary.occupied_slots;
        if (totalEl) totalEl.textContent = summary.total_slots;

    } catch (error) {
        console.error('Error fetching parking summary stats:', error);
    }
}

/**
 * 4. Fetch Smart Guidance Recommendation from GET /api/parking-recommendation
 */
async function loadParkingRecommendation(strategy = 'nearest') {
    try {
        // Remove previous recommendation highlight
        document.querySelectorAll('.slot-overlay.status-recommended').forEach(el => {
            el.classList.remove('status-recommended');
        });

        const urlParams = new URLSearchParams(window.location.search);
        let rawNavRecSlot = urlParams.get('recommended') || urlParams.get('highlight') || urlParams.get('slot');

        // Fetch recommendation from backend API
        const response = await fetch(`/api/parking-recommendation?strategy=${strategy}`);
        const rec = response.ok ? await response.json() : {};

        let validRecSlot = null;

        // Check navRecSlot eligibility against merged client state: MUST be AVAILABLE
        if (rawNavRecSlot) {
            const formattedNav = String(rawNavRecSlot).padStart(2, '0');
            if (window.ParkingMapState.slots[formattedNav] === 'available') {
                validRecSlot = formattedNav;
            }
        }

        // Fallback to backend recommendation if navRecSlot is not valid or available
        if (!validRecSlot && rec.recommended_slot_number) {
            const formattedRec = String(rec.recommended_slot_number).padStart(2, '0');
            if (window.ParkingMapState.slots[formattedRec] === 'available') {
                validRecSlot = formattedRec;
            }
        }

        // Client-side fallback if backend slot is reserved/occupied in merged client state
        if (!validRecSlot) {
            // Find first available slot in client state
            const availableNums = Object.keys(window.ParkingMapState.slots)
                .filter(num => window.ParkingMapState.slots[num] === 'available')
                .sort((a, b) => parseInt(a, 10) - parseInt(b, 10));

            if (availableNums.length > 0) {
                validRecSlot = availableNums[0];
            }
        }

        if (validRecSlot) {
            const formattedNum = String(validRecSlot).padStart(2, '0');
            const targetEl = document.getElementById(`slot-${formattedNum}`);
            if (targetEl && targetEl.classList.contains('status-available')) {
                targetEl.classList.add('status-recommended');
            }
        }

        // Update UI Guidance Card Elements if present
        const recNumEl = document.getElementById('guidance-recommended-slot');
        const recReasonEl = document.getElementById('guidance-reason');
        const recStrategyEl = document.getElementById('guidance-strategy');

        if (recNumEl) recNumEl.textContent = validRecSlot ? `#${validRecSlot}` : 'No Available Slot';
        if (recReasonEl) recReasonEl.textContent = validRecSlot ? (rec.guidance_reason || 'Closest available slot') : 'No Available Slot';
        if (recStrategyEl) recStrategyEl.textContent = rec.strategy_used ? rec.strategy_used.toUpperCase() : 'NEAREST';

    } catch (error) {
        console.error('Error fetching parking recommendation:', error);
    }
}

/**
 * Toast Notification System
 */
function showToast(type, title, message) {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const icon = (type === 'success') ? '✅' : '⚠️';

    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `
        <span class="toast-icon">${icon}</span>
        <div class="toast-content">
            <div class="toast-title">${title}</div>
            <div class="toast-message">${message}</div>
        </div>
    `;

    container.appendChild(toast);

    // Auto Dismiss after 4 seconds
    setTimeout(() => {
        toast.style.opacity = '0';
        setTimeout(() => toast.remove(), 300);
    }, 4000);
}

// ==========================================================================
// PHASE 5.2 RESERVATION BEHAVIOR CONTROLLER (SINGLE SLOT SELECTION & UI FLOW)
// ==========================================================================

/**
 * Selects an available slot for reservation. Ensures ONLY ONE slot is selected at a time.
 */
function selectSlotForReservation(slotNumber) {
    const formattedNum = String(slotNumber || '01').padStart(2, '0');
    const currentStatus = window.ParkingMapState.slots[formattedNum] || 'available';

    // Only AVAILABLE slots can be selected for reservation
    if (currentStatus !== 'available') return;

    // Deselect previously selected slot if any (Enforce 1 slot selected at a time rule)
    if (window.ParkingMapState.selectedSlot && window.ParkingMapState.selectedSlot !== formattedNum) {
        const prevSlotNum = window.ParkingMapState.selectedSlot;
        if (window.ParkingMapState.slots[prevSlotNum] === 'available') {
            const prevSlotEl = document.getElementById(`slot-${prevSlotNum}`);
            if (prevSlotEl) prevSlotEl.classList.remove('status-selected');
        }
    }

    // Set new active selected slot
    window.ParkingMapState.selectedSlot = formattedNum;

    // Highlight newly selected slot with glowing cyan outline (does NOT turn red like occupied)
    const targetSlotEl = document.getElementById(`slot-${formattedNum}`);
    if (targetSlotEl) {
        targetSlotEl.classList.add('status-selected');
    }

    // Open/Update reservation modal for this selected slot
    openReservationModal(formattedNum);
}

/**
 * Opens reservation modal UI on the same page centered.
 */
function openReservationModal(slotNumber = '01') {
    const formattedNum = String(slotNumber || '01').padStart(2, '0');
    window.ParkingMapState.activeModalSlot = formattedNum;

    const slotDisplayEl = document.getElementById('modal-slot-display');
    const zoneDisplayEl = document.getElementById('modal-zone-display');

    if (slotDisplayEl) slotDisplayEl.textContent = `Slot #${formattedNum}`;
    if (zoneDisplayEl) zoneDisplayEl.textContent = "Zone A - Main Lot";

    resetReservationFormUI();

    const backdrop = document.getElementById('reservation-modal-backdrop');
    if (backdrop) backdrop.style.display = 'flex';

    setupVehicleNumberInputEnforcer();
    setupMobileNumberInputEnforcer();

    setTimeout(() => {
        const userNameInput = document.getElementById('res-user-name');
        if (userNameInput) userNameInput.focus();
    }, 100);
}

/**
 * Real-time character-by-character vehicle number format enforcer.
 * Strictly enforces:
 * - Spaced mode:   [A-Z]{2} [0-9]{2} [A-Z]{2} [0-9]{4} (max 13 chars)
 * - Unspaced mode: [A-Z]{2}[0-9]{2}[A-Z]{2}[0-9]{4}   (max 10 chars)
 * Automatically converts lowercase to UPPERCASE and blocks invalid input immediately.
 */
function isValidPartialVehicleNumber(str) {
    if (!str) return true;
    if (str.length > 13) return false;

    // First char must be a letter
    if (!/^[A-Z]$/.test(str[0])) return false;
    // Second char must be a letter if present
    if (str.length >= 2 && !/^[A-Z]$/.test(str[1])) return false;
    if (str.length <= 2) return true;

    // Position 2 determines Spaced or Unspaced mode
    if (str[2] === ' ') {
        // Spaced format: AA NN AA NNNN (max 13 chars)
        const expected = [
            /[A-Z]/, /[A-Z]/, / /,
            /[0-9]/, /[0-9]/, / /,
            /[A-Z]/, /[A-Z]/, / /,
            /[0-9]/, /[0-9]/, /[0-9]/, /[0-9]/
        ];
        if (str.length > expected.length) return false;
        for (let i = 2; i < str.length; i++) {
            if (!expected[i].test(str[i])) return false;
        }
        return true;
    } else {
        // Unspaced format: AANNAANNNN (max 10 chars)
        const expected = [
            /[A-Z]/, /[A-Z]/,
            /[0-9]/, /[0-9]/,
            /[A-Z]/, /[A-Z]/,
            /[0-9]/, /[0-9]/, /[0-9]/, /[0-9]/
        ];
        if (str.length > expected.length) return false;
        for (let i = 2; i < str.length; i++) {
            if (!expected[i].test(str[i])) return false;
        }
        return true;
    }
}

function setupVehicleNumberInputEnforcer() {
    const vehicleInput = document.getElementById('res-vehicle-number');
    if (!vehicleInput || vehicleInput.dataset.enforcerBound) return;
    vehicleInput.dataset.enforcerBound = "true";
    vehicleInput._lastValid = vehicleInput.value.toUpperCase();

    vehicleInput.addEventListener('keydown', () => {
        vehicleInput._lastValid = vehicleInput.value.toUpperCase();
    });

    vehicleInput.addEventListener('input', () => {
        const raw = vehicleInput.value.toUpperCase();
        if (isValidPartialVehicleNumber(raw)) {
            vehicleInput._lastValid = raw;
            vehicleInput.value = raw;
        } else {
            vehicleInput.value = vehicleInput._lastValid || "";
        }
    });

    vehicleInput.addEventListener('paste', (e) => {
        e.preventDefault();
        const text = (e.clipboardData || window.clipboardData).getData('text').toUpperCase().trim();
        if (isValidPartialVehicleNumber(text)) {
            vehicleInput.value = text;
            vehicleInput._lastValid = text;
        }
    });
}

/**
 * Real-time character-by-character mobile number format enforcer.
 * Strictly enforces:
 * - Digits ONLY (0-9).
 * - Exactly up to 10 digits (stops accepting input after 10 digits; 11th digit is blocked).
 * - No spaces anywhere.
 * - No alphabetic characters.
 * - No special characters.
 */
function setupMobileNumberInputEnforcer() {
    const phoneInput = document.getElementById('res-phone-number');
    if (!phoneInput || phoneInput.dataset.enforcerBound) return;
    phoneInput.dataset.enforcerBound = "true";

    // Reject non-digit keystrokes and prevent typing beyond 10 digits
    phoneInput.addEventListener('keydown', (e) => {
        // Allow navigation and editing control keys
        const allowedKeys = [
            'Backspace', 'Delete', 'ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown',
            'Tab', 'Enter', 'Escape', 'Home', 'End'
        ];
        if (allowedKeys.includes(e.key)) return;

        // Allow browser standard command shortcuts (Ctrl/Cmd + A, C, V, X, Z)
        if (e.ctrlKey || e.metaKey) return;

        // Reject space immediately
        if (e.key === ' ' || e.code === 'Space') {
            e.preventDefault();
            return;
        }

        // Allow only single numeric digits (0-9)
        if (!/^[0-9]$/.test(e.key)) {
            e.preventDefault();
            return;
        }

        // Prevent 11th digit if already 10 digits and no text is selected to be replaced
        const selStart = phoneInput.selectionStart;
        const selEnd = phoneInput.selectionEnd;
        const selLength = (selEnd !== null && selStart !== null) ? (selEnd - selStart) : 0;
        if (phoneInput.value.length >= 10 && selLength === 0) {
            e.preventDefault();
            return;
        }
    });

    // Input event sanitization (catches mobile keyboards, voice typing, autofill, IME, drag-and-drop)
    phoneInput.addEventListener('input', () => {
        const sanitized = phoneInput.value.replace(/[^0-9]/g, '').slice(0, 10);
        if (phoneInput.value !== sanitized) {
            phoneInput.value = sanitized;
        }
    });

    // Paste event sanitization (strips non-digits and caps at 10 total digits)
    phoneInput.addEventListener('paste', (e) => {
        e.preventDefault();
        const clipboard = (e.clipboardData || window.clipboardData).getData('text') || '';
        const digits = clipboard.replace(/[^0-9]/g, '');
        const current = phoneInput.value;
        const start = phoneInput.selectionStart !== null ? phoneInput.selectionStart : current.length;
        const end = phoneInput.selectionEnd !== null ? phoneInput.selectionEnd : current.length;
        const combined = (current.slice(0, start) + digits + current.slice(end)).replace(/[^0-9]/g, '').slice(0, 10);
        phoneInput.value = combined;
    });
}

/**
 * Closes reservation modal UI and clears temporary selected slot highlight if not reserved.
 */
function closeReservationModal() {
    const backdrop = document.getElementById('reservation-modal-backdrop');
    if (backdrop) backdrop.style.display = 'none';

    // Revert selected highlight if reservation was not completed
    if (window.ParkingMapState.selectedSlot) {
        const slotNum = window.ParkingMapState.selectedSlot;
        if (window.ParkingMapState.slots[slotNum] === 'available') {
            const slotEl = document.getElementById(`slot-${slotNum}`);
            if (slotEl) slotEl.classList.remove('status-selected');
        }
        window.ParkingMapState.selectedSlot = null;
    }

    resetReservationFormUI();
}

function resetReservationFormUI() {
    ['res-user-name', 'res-vehicle-number', 'res-phone-number'].forEach(id => {
        const el = document.getElementById(id);
        if (el) {
            el.value = '';
            el.classList.remove('is-invalid');
            if (el._lastValid !== undefined) el._lastValid = '';
        }
    });

    ['err-user-name', 'err-vehicle-number', 'err-phone-number'].forEach(id => {
        const el = document.getElementById(id);
        if (el) el.textContent = '';
    });
}

/**
 * Handles reservation form submit.
 * Sends POST /api/v1/reservations request to persist reservation in backend database,
 * then updates selected slot to RESERVED state (amber badge/border, non-clickable, not occupied).
 */
async function handleReservationUISubmit(event) {
    if (event && typeof event.preventDefault === 'function') {
        event.preventDefault();
    }

    const userNameEl = document.getElementById('res-user-name');
    const vehicleNumEl = document.getElementById('res-vehicle-number');
    const phoneNumEl = document.getElementById('res-phone-number');

    const errNameEl = document.getElementById('err-user-name');
    const errVehicleEl = document.getElementById('err-vehicle-number');
    const errPhoneEl = document.getElementById('err-phone-number');

    // Reset previous error classes and messages
    ['res-user-name', 'res-vehicle-number', 'res-phone-number'].forEach(id => {
        const el = document.getElementById(id);
        if (el) el.classList.remove('is-invalid');
    });
    ['err-user-name', 'err-vehicle-number', 'err-phone-number'].forEach(id => {
        const el = document.getElementById(id);
        if (el) el.textContent = '';
    });

    const userName = userNameEl ? userNameEl.value.trim() : '';
    const vehicleNum = vehicleNumEl ? vehicleNumEl.value.trim().toUpperCase() : '';
    const phoneNum = phoneNumEl ? phoneNumEl.value : '';

    let isValid = true;

    if (!userName) {
        if (errNameEl) errNameEl.textContent = "User Name is required.";
        if (userNameEl) userNameEl.classList.add('is-invalid');
        isValid = false;
    }

    // Vehicle Number Validation: AA NN AA NNNN (e.g. AG 37 AH 1234 or AG37AH1234)
    const VEHICLE_REGEX = /^(?:[A-Z]{2} [0-9]{2} [A-Z]{2} [0-9]{4}|[A-Z]{2}[0-9]{2}[A-Z]{2}[0-9]{4})$/;
    if (!vehicleNum) {
        if (errVehicleEl) errVehicleEl.textContent = "Vehicle Number is required.";
        if (vehicleNumEl) vehicleNumEl.classList.add('is-invalid');
        isValid = false;
    } else if (!VEHICLE_REGEX.test(vehicleNum)) {
        if (errVehicleEl) errVehicleEl.textContent = "Invalid format. Expected: AA NN AA NNNN (e.g., AG 37 AH 1234 or AG37AH1234).";
        if (vehicleNumEl) vehicleNumEl.classList.add('is-invalid');
        isValid = false;
    }

    // Mobile Number Validation: Exactly 10 digits, digits only, no spaces or special characters
    const PHONE_REGEX = /^[0-9]{10}$/;
    if (!phoneNum || !PHONE_REGEX.test(phoneNum)) {
        if (errPhoneEl) errPhoneEl.textContent = "Mobile number must contain exactly 10 digits.";
        if (phoneNumEl) phoneNumEl.classList.add('is-invalid');
        isValid = false;
    }

    if (!isValid) return;

    const slotNum = window.ParkingMapState.selectedSlot || window.ParkingMapState.activeModalSlot || '01';
    const slotIdNum = parseInt(slotNum, 10);

    const submitBtn = document.getElementById('btn-reserve-submit');
    const btnText = document.getElementById('reserve-btn-text');
    if (submitBtn) submitBtn.disabled = true;
    if (btnText) btnText.textContent = "Reserving...";

    try {
        const response = await fetch('/api/v1/reservations', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                slot_id: slotIdNum,
                user_name: userName,
                vehicle_number: vehicleNum,
                phone_number: phoneNum
            })
        });

        if (!response.ok) {
            const errData = await response.json().catch(() => ({}));
            const msg = errData.detail || errData.message || `HTTP ${response.status}`;
            throw new Error(msg);
        }

        const resData = await response.json();

        // Update global state to RESERVED
        window.ParkingMapState.slots[slotNum] = 'reserved';

        // Update DOM element to RESERVED state (amber border/fill, non-clickable, distinct from occupied red)
        const slotEl = document.getElementById(`slot-${slotNum}`);
        if (slotEl) {
            slotEl.classList.remove('status-available', 'status-occupied', 'status-selected', 'status-recommended');
            slotEl.classList.add('status-reserved');
        }

        // Update Tooltip Badge to RESERVED
        const tooltipBadge = document.getElementById(`tooltip-badge-${slotNum}`);
        if (tooltipBadge) {
            tooltipBadge.textContent = 'RESERVED';
            tooltipBadge.className = 'tooltip-status-badge reserved';
        }

        console.log("Reservation created on backend:", resData);
        showToast('success', 'Slot Reserved Successfully', `Slot #${slotNum} is reserved (${resData.reservation_id}).`);

        // Clear selectedSlot tracking reference so closeReservationModal doesn't un-highlight
        window.ParkingMapState.selectedSlot = null;

        closeReservationModal();

        // Update legend statistics counters
        updateLegendCountsFromState();

    } catch (err) {
        console.error("Error creating reservation via API:", err);
        showToast('error', 'Reservation Failed', err.message || 'Could not process reservation.');
    } finally {
        if (submitBtn) submitBtn.disabled = false;
        if (btnText) btnText.textContent = "Reserve Slot";
    }
}

/**
 * Updates legend counts from local ParkingMapState
 */
function updateLegendCountsFromState() {
    const slots = window.ParkingMapState.slots;
    let availCount = 0, occCount = 0, resCount = 0;

    Object.values(slots).forEach(status => {
        const s = (status || '').toLowerCase();
        if (s === 'occupied') occCount++;
        else if (s === 'reserved') resCount++;
        else availCount++;
    });

    const availEl = document.getElementById('map-available-count');
    const occEl = document.getElementById('map-occupied-count');
    const resEl = document.getElementById('map-reserved-count');

    if (availEl) availEl.textContent = availCount;
    if (occEl) occEl.textContent = occCount;
    if (resEl) resEl.textContent = resCount;
}

/**
 * Handles clicks on reservation modal backdrop.
 * If user clicks another available slot under the backdrop, updates selection to that slot.
 * Otherwise, closes the modal.
 */
function handleBackdropClick(event) {
    if (event.target.id === 'reservation-modal-backdrop') {
        const backdrop = document.getElementById('reservation-modal-backdrop');
        if (backdrop) backdrop.style.pointerEvents = 'none';

        const elementUnder = document.elementFromPoint(event.clientX, event.clientY);

        if (backdrop) backdrop.style.pointerEvents = 'auto';

        const slotEl = elementUnder ? elementUnder.closest('.slot-overlay') : null;
        if (slotEl) {
            const slotNum = slotEl.getAttribute('data-slot-id');
            const status = window.ParkingMapState.slots[slotNum] || 'available';
            if (status === 'available') {
                selectSlotForReservation(slotNum);
                return;
            }
        }

        closeReservationModal();
    }
}

// Expose globally for testing
window.selectSlotForReservation = selectSlotForReservation;
window.openReservationModal = openReservationModal;
window.closeReservationModal = closeReservationModal;
window.handleReservationUISubmit = handleReservationUISubmit;
window.handleBackdropClick = handleBackdropClick;

