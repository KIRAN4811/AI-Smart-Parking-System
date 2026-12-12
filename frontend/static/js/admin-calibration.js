/**
 * Admin Parking Management & Calibration Controller (Phase 6.2 Full Implementation)
 * Handles visual drag/resize calibration, live status monitoring (Available, Occupied, Reserved),
 * reservation detail display, slot search & filtering, and database synchronization.
 */

window.CalibrationState = {
    slots: [],
    selectedSlotIndex: null,
    isDragging: false,
    isResizing: false,
    activeHandle: null,
    dragStartPos: { x: 0, y: 0 },
    initialSlotCoords: null,
    isPreviewMode: false
};

document.addEventListener('DOMContentLoaded', () => {
    initCalibrationEngine();
});

function initCalibrationEngine() {
    const overlay = document.getElementById('calibration-overlay');
    const viewport = document.getElementById('calibration-viewport');
    
    if (!overlay || !viewport) return;

    // Load initial slots and reservations from server
    loadSlotsFromServer();

    // Setup Toolbar Buttons
    const btnAdd = document.getElementById('btn-add-slot');
    const btnReset = document.getElementById('btn-reset-calibration');
    const btnPreview = document.getElementById('btn-toggle-preview');
    const btnSave = document.getElementById('btn-save-calibration');
    const btnDelete = document.getElementById('btn-delete-slot');
    const btnApply = document.getElementById('btn-update-slot');
    const btnRefresh = document.getElementById('btn-refresh-status');

    if (btnAdd) btnAdd.addEventListener('click', addNewSlot);
    if (btnReset) btnReset.addEventListener('click', loadSlotsFromServer);
    if (btnPreview) btnPreview.addEventListener('click', togglePreviewMode);
    if (btnSave) btnSave.addEventListener('click', saveCalibrationToServer);
    if (btnDelete) btnDelete.addEventListener('click', deleteSelectedSlot);
    if (btnApply) btnApply.addEventListener('click', applyEditorChanges);
    if (btnRefresh) btnRefresh.addEventListener('click', loadSlotsFromServer);

    // Setup Search & Status Filter Inputs
    const searchInput = document.getElementById('admin-slot-search');
    const filterSelect = document.getElementById('admin-slot-filter');

    if (searchInput) {
        let debounceTimer;
        searchInput.addEventListener('input', () => {
            clearTimeout(debounceTimer);
            debounceTimer = setTimeout(() => renderAdminSlotsGrid(), 200);
        });
    }

    if (filterSelect) {
        filterSelect.addEventListener('change', () => renderAdminSlotsGrid());
    }

    // Setup Form Real-time Inputs
    ['prop-slot-number', 'prop-x', 'prop-y', 'prop-w', 'prop-h'].forEach(id => {
        const input = document.getElementById(id);
        if (input) {
            input.addEventListener('input', applyEditorChanges);
        }
    });

    // Global Mouse Listeners for Drag and Resize Operations
    window.addEventListener('mousemove', handleGlobalMouseMove);
    window.addEventListener('mouseup', handleGlobalMouseUp);

    // Deselect slot when clicking blank area on overlay
    overlay.addEventListener('click', (e) => {
        if (e.target === overlay) {
            deselectSlot();
        }
    });

    // Initialize Admin AI Detection Controls
    initAIDetectionControls();
}

/**
 * Fetch 42 parking slots & active reservations from backend
 */
async function loadSlotsFromServer() {
    try {
        const [slotsRes, resRes] = await Promise.allSettled([
            fetch('/api/parking-slots'),
            fetch('/api/v1/reservations?status=ACTIVE')
        ]);

        if (slotsRes.status !== 'fulfilled' || !slotsRes.value.ok) {
            throw new Error(`HTTP ${slotsRes.value ? slotsRes.value.status : 'Error'}`);
        }
        
        const data = await slotsRes.value.json();

        // Process Active Reservations Map
        let resMap = {};
        if (resRes.status === 'fulfilled' && resRes.value.ok) {
            const resList = await resRes.value.json();
            if (Array.isArray(resList)) {
                resList.forEach(r => {
                    const rawNum = r.slot_number || r.slot_id || (r.parking_slot ? r.parking_slot.slot_number : null);
                    if (rawNum) {
                        const key = String(rawNum).padStart(2, '0');
                        resMap[key] = r;
                    }
                });
            }
        }

        CalibrationState.slots = data.map(s => {
            const slotNum = String(s.slot_number).padStart(2, '0');
            let finalStatus = (s.status || 'available').toLowerCase();

            const activeRes = resMap[slotNum];
            if (activeRes && finalStatus !== 'occupied') {
                finalStatus = 'reserved';
            }

            return {
                slot_number: slotNum,
                x_coordinate: parseFloat(s.x_coordinate),
                y_coordinate: parseFloat(s.y_coordinate),
                width: parseFloat(s.width),
                height: parseFloat(s.height),
                status: finalStatus,
                reservation: activeRes || null,
                zone: s.zone_name || 'Zone A - Main Lot'
            };
        });

        CalibrationState.selectedSlotIndex = null;
        renderCalibrationSlots();
        renderAdminSlotsGrid();
        updateEditorForm();
        updateAdminSummaryStats();

        showStatusBadge("Loaded 42 slots & live state from backend", "badge-blue");

    } catch (err) {
        console.error("Failed to load parking slots data:", err);
        showStatusBadge("Error loading from server", "badge-red");
    }
}

/**
 * Render all slot overlays on interactive map
 */
function renderCalibrationSlots() {
    const overlay = document.getElementById('calibration-overlay');
    if (!overlay) return;

    overlay.innerHTML = '';

    CalibrationState.slots.forEach((slot, index) => {
        const el = document.createElement('div');
        const isSelected = (index === CalibrationState.selectedSlotIndex) && !CalibrationState.isPreviewMode;
        const statusClass = slot.status ? `status-${slot.status.toLowerCase()}` : 'status-available';
        
        el.className = `slot-overlay ${statusClass} ${isSelected ? 'selected-slot' : ''} ${CalibrationState.isPreviewMode ? '' : 'calibration-mode'}`;
        el.style.left = `${slot.x_coordinate}%`;
        el.style.top = `${slot.y_coordinate}%`;
        el.style.width = `${slot.width}%`;
        el.style.height = `${slot.height}%`;
        el.dataset.index = index;

        el.innerHTML = `<span class="slot-label">${slot.slot_number}</span>`;

        if (isSelected && !CalibrationState.isPreviewMode) {
            ['nw', 'ne', 'sw', 'se'].forEach(dir => {
                const handle = document.createElement('div');
                handle.className = `resize-handle handle-${dir}`;
                handle.dataset.handle = dir;
                handle.dataset.index = index;
                el.appendChild(handle);
            });
        }

        // Click & Mouse Down Events
        el.addEventListener('mousedown', (e) => handleSlotMouseDown(e, index));

        overlay.appendChild(el);
    });
}

/**
 * Slot Drag & Resize Mouse Down Handler
 */
function handleSlotMouseDown(e, index) {
    if (CalibrationState.isPreviewMode) return;

    e.stopPropagation();
    selectSlot(index);

    const handle = e.target.closest('.resize-handle');
    if (handle) {
        CalibrationState.isResizing = true;
        CalibrationState.activeHandle = handle.dataset.handle;
    } else {
        CalibrationState.isDragging = true;
    }

    CalibrationState.dragStartPos = { x: e.clientX, y: e.clientY };
    const slot = CalibrationState.slots[index];
    CalibrationState.initialSlotCoords = { ...slot };
}

/**
 * Global Mouse Move Handler for Dragging and Resizing
 */
function handleGlobalMouseMove(e) {
    if (!CalibrationState.isDragging && !CalibrationState.isResizing) return;
    if (CalibrationState.selectedSlotIndex === null) return;

    const viewport = document.getElementById('calibration-viewport');
    if (!viewport) return;

    const rect = viewport.getBoundingClientRect();
    const deltaX = ((e.clientX - CalibrationState.dragStartPos.x) / rect.width) * 100;
    const deltaY = ((e.clientY - CalibrationState.dragStartPos.y) / rect.height) * 100;

    const slot = CalibrationState.slots[CalibrationState.selectedSlotIndex];
    const initial = CalibrationState.initialSlotCoords;

    if (CalibrationState.isDragging) {
        let newX = Math.max(0, Math.min(100 - initial.width, initial.x_coordinate + deltaX));
        let newY = Math.max(0, Math.min(100 - initial.height, initial.y_coordinate + deltaY));
        slot.x_coordinate = Math.round(newX * 100) / 100;
        slot.y_coordinate = Math.round(newY * 100) / 100;
    } else if (CalibrationState.isResizing) {
        const handle = CalibrationState.activeHandle;

        if (handle.includes('e')) {
            let newW = Math.max(1, Math.min(100 - initial.x_coordinate, initial.width + deltaX));
            slot.width = Math.round(newW * 100) / 100;
        }
        if (handle.includes('s')) {
            let newH = Math.max(1, Math.min(100 - initial.y_coordinate, initial.height + deltaY));
            slot.height = Math.round(newH * 100) / 100;
        }
        if (handle.includes('w')) {
            let newW = Math.max(1, initial.width - deltaX);
            let newX = initial.x_coordinate + (initial.width - newW);
            if (newX >= 0) {
                slot.x_coordinate = Math.round(newX * 100) / 100;
                slot.width = Math.round(newW * 100) / 100;
            }
        }
        if (handle.includes('n')) {
            let newH = Math.max(1, initial.height - deltaY);
            let newY = initial.y_coordinate + (initial.height - newH);
            if (newY >= 0) {
                slot.y_coordinate = Math.round(newY * 100) / 100;
                slot.height = Math.round(newH * 100) / 100;
            }
        }
    }

    renderCalibrationSlots();
    updateEditorForm();
}

/**
 * Global Mouse Up Handler
 */
function handleGlobalMouseUp() {
    if (CalibrationState.isDragging || CalibrationState.isResizing) {
        CalibrationState.isDragging = false;
        CalibrationState.isResizing = false;
        CalibrationState.activeHandle = null;
    }
}

/**
 * Select a slot by index
 */
function selectSlot(index) {
    CalibrationState.selectedSlotIndex = index;
    renderCalibrationSlots();
    renderAdminSlotsGrid();
    updateEditorForm();
}

/**
 * Deselect current slot
 */
function deselectSlot() {
    CalibrationState.selectedSlotIndex = null;
    renderCalibrationSlots();
    renderAdminSlotsGrid();
    updateEditorForm();
}

/**
 * Render all 42 slots in bottom grid panel with filter and search
 */
function renderAdminSlotsGrid() {
    const gridContainer = document.getElementById('admin-slots-grid');
    const countTag = document.getElementById('slots-count-filtered-tag');
    if (!gridContainer) return;

    const searchValue = (document.getElementById('admin-slot-search')?.value || '').trim().toLowerCase();
    const filterValue = (document.getElementById('admin-slot-filter')?.value || 'ALL').toUpperCase();

    const filtered = CalibrationState.slots.filter(s => {
        const numStr = String(s.slot_number).toLowerCase();
        const matchSearch = !searchValue || numStr.includes(searchValue);

        const statusUpper = (s.status || 'AVAILABLE').toUpperCase();
        const matchFilter = filterValue === 'ALL' || statusUpper === filterValue;

        return matchSearch && matchFilter;
    });

    if (countTag) {
        countTag.textContent = `Showing ${filtered.length} / ${CalibrationState.slots.length} Slots`;
    }

    if (filtered.length === 0) {
        gridContainer.innerHTML = `<div style="grid-column: 1 / -1; text-align: center; color: #94a3b8; padding: 2rem;">No parking slots match the selected search/filter criteria.</div>`;
        return;
    }

    gridContainer.innerHTML = filtered.map((s) => {
        const originalIndex = CalibrationState.slots.findIndex(slot => slot.slot_number === s.slot_number);
        const isSelected = (originalIndex === CalibrationState.selectedSlotIndex);
        const st = (s.status || 'available').toLowerCase();

        let badgeStyle = 'background: rgba(37, 99, 235, 0.2); color: #60a5fa; border: 1px solid #3b82f6;';
        let statusText = 'AVAILABLE';
        let borderColor = 'rgba(51, 65, 85, 0.6)';

        if (st === 'occupied') {
            badgeStyle = 'background: rgba(239, 68, 68, 0.2); color: #f87171; border: 1px solid #ef4444;';
            statusText = 'OCCUPIED';
        } else if (st === 'reserved') {
            badgeStyle = 'background: rgba(245, 158, 11, 0.2); color: #fbbf24; border: 1px solid #f59e0b;';
            statusText = 'RESERVED';
        }

        if (isSelected) {
            borderColor = '#60a5fa';
        }

        return `
            <div class="admin-slot-card" 
                 onclick="selectSlot(${originalIndex})"
                 style="padding: 0.8rem; border-radius: 8px; cursor: pointer; transition: all 0.2s ease; border: 1.5px solid ${borderColor}; background: ${isSelected ? 'rgba(30, 41, 59, 0.95)' : 'rgba(15, 23, 42, 0.7)'}; text-align: center;">
                <div style="font-weight: 800; font-size: 1.1rem; color: #ffffff;">Slot #${s.slot_number}</div>
                <div style="font-size: 0.75rem; margin-top: 0.3rem;" class="badge" style="${badgeStyle}">${statusText}</div>
            </div>
        `;
    }).join('');
}

/**
 * Update Side Panel Details Form & Active Reservation Info
 */
function updateEditorForm() {
    const container = document.getElementById('slot-details-container');
    const hint = document.getElementById('editor-hint');
    if (!container || !hint) return;

    if (CalibrationState.selectedSlotIndex === null || !CalibrationState.slots[CalibrationState.selectedSlotIndex]) {
        container.style.display = 'none';
        hint.style.display = 'block';
        return;
    }

    container.style.display = 'block';
    hint.style.display = 'none';

    const slot = CalibrationState.slots[CalibrationState.selectedSlotIndex];
    const numEl = document.getElementById('detail-slot-number');
    const statusBadge = document.getElementById('detail-slot-status-badge');
    const zoneEl = document.getElementById('detail-slot-zone');
    const resCard = document.getElementById('detail-reservation-card');

    if (numEl) numEl.textContent = `Slot #${slot.slot_number}`;
    if (zoneEl) zoneEl.textContent = slot.zone || 'Zone A - Main Lot';

    const st = (slot.status || 'available').toUpperCase();
    if (statusBadge) {
        statusBadge.textContent = st;
        if (st === 'AVAILABLE') {
            statusBadge.className = 'badge badge-blue';
        } else if (st === 'OCCUPIED') {
            statusBadge.className = 'badge badge-red';
        } else if (st === 'RESERVED') {
            statusBadge.className = 'badge badge-yellow';
        }
    }

    // Render Active Reservation Info if RESERVED
    if (st === 'RESERVED' && slot.reservation) {
        if (resCard) resCard.style.display = 'block';
        const r = slot.reservation;
        
        const resIdEl = document.getElementById('res-detail-id');
        const nameEl = document.getElementById('res-detail-name');
        const vehicleEl = document.getElementById('res-detail-vehicle');
        const phoneEl = document.getElementById('res-detail-phone');
        const resStatusEl = document.getElementById('res-detail-status');

        if (resIdEl) resIdEl.textContent = r.reservation_id || `RES-${r.id}`;
        if (nameEl) nameEl.textContent = r.driver_name || r.user_name || 'N/A';
        if (vehicleEl) vehicleEl.textContent = r.vehicle_number || 'N/A';
        if (phoneEl) phoneEl.textContent = r.phone_number || 'N/A';
        if (resStatusEl) resStatusEl.textContent = (r.reservation_status || r.status || 'ACTIVE').toUpperCase();
    } else {
        if (resCard) resCard.style.display = 'none';
    }

    // Form inputs
    document.getElementById('prop-slot-number').value = slot.slot_number;
    document.getElementById('prop-x').value = slot.x_coordinate;
    document.getElementById('prop-y').value = slot.y_coordinate;
    document.getElementById('prop-w').value = slot.width;
    document.getElementById('prop-h').value = slot.height;
}

/**
 * Apply changes from Editor Form inputs to selected slot object
 */
function applyEditorChanges() {
    if (CalibrationState.selectedSlotIndex === null) return;

    const slot = CalibrationState.slots[CalibrationState.selectedSlotIndex];
    const numInput = document.getElementById('prop-slot-number').value.trim();
    const xInput = parseFloat(document.getElementById('prop-x').value);
    const yInput = parseFloat(document.getElementById('prop-y').value);
    const wInput = parseFloat(document.getElementById('prop-w').value);
    const hInput = parseFloat(document.getElementById('prop-h').value);

    if (numInput) slot.slot_number = numInput;
    if (!isNaN(xInput)) slot.x_coordinate = xInput;
    if (!isNaN(yInput)) slot.y_coordinate = yInput;
    if (!isNaN(wInput)) slot.width = wInput;
    if (!isNaN(hInput)) slot.height = hInput;

    renderCalibrationSlots();
    renderAdminSlotsGrid();
}

/**
 * Add a new parking slot rectangle
 */
function addNewSlot() {
    const nextNum = String(CalibrationState.slots.length + 1).padStart(2, '0');
    const newSlot = {
        slot_number: nextNum,
        x_coordinate: 40.0,
        y_coordinate: 40.0,
        width: 6.3,
        height: 14.0,
        status: 'available',
        zone: 'Zone A - Main Lot'
    };

    CalibrationState.slots.push(newSlot);
    selectSlot(CalibrationState.slots.length - 1);
    updateAdminSummaryStats();
    showStatusBadge(`Added Slot ${nextNum}`, "badge-blue");
}

/**
 * Delete selected slot
 */
function deleteSelectedSlot() {
    if (CalibrationState.selectedSlotIndex === null) return;

    const deletedNum = CalibrationState.slots[CalibrationState.selectedSlotIndex].slot_number;
    CalibrationState.slots.splice(CalibrationState.selectedSlotIndex, 1);
    deselectSlot();
    updateAdminSummaryStats();
    showStatusBadge(`Deleted Slot ${deletedNum}`, "badge-red");
}

/**
 * Toggle Live Preview Mode
 */
function togglePreviewMode() {
    CalibrationState.isPreviewMode = !CalibrationState.isPreviewMode;
    const btnPreview = document.getElementById('btn-toggle-preview');

    if (CalibrationState.isPreviewMode) {
        if (btnPreview) btnPreview.innerHTML = '✏️ Edit Mode';
        showStatusBadge("Preview Mode Active", "badge-green");
    } else {
        if (btnPreview) btnPreview.innerHTML = '👁️ Preview Calibration';
        showStatusBadge("Monitoring Mode", "badge-blue");
    }

    renderCalibrationSlots();
}

/**
 * Save calibrated slots to database
 */
async function saveCalibrationToServer() {
    const btnSave = document.getElementById('btn-save-calibration');
    if (btnSave) {
        btnSave.disabled = true;
        btnSave.innerHTML = '⏳ Saving...';
    }

    try {
        const payload = {
            slots: CalibrationState.slots.map(s => ({
                slot_number: String(s.slot_number).padStart(2, '0'),
                x_coordinate: parseFloat(s.x_coordinate),
                y_coordinate: parseFloat(s.y_coordinate),
                width: parseFloat(s.width),
                height: parseFloat(s.height)
            }))
        };

        const res = await fetch('/api/parking-slots/calibrate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        if (!res.ok) throw new Error(`HTTP ${res.status}`);

        showStatusBadge("Saved calibration coordinates to backend!", "badge-green");
        await loadSlotsFromServer();

    } catch (err) {
        console.error("Failed to save calibration:", err);
        showStatusBadge("Failed to save calibration", "badge-red");
    } finally {
        if (btnSave) {
            btnSave.disabled = false;
            btnSave.innerHTML = '💾 Save Calibration to SQLite';
        }
    }
}

/**
 * Helper to display temporary status badge message
 */
function showStatusBadge(msg, badgeClass) {
    const badge = document.getElementById('calibration-status-badge');
    if (!badge) return;

    badge.className = `badge ${badgeClass}`;
    badge.textContent = msg;
}

/**
 * Recalculate and render Admin Parking Summary Statistics Counters
 */
function updateAdminSummaryStats() {
    const totalEl = document.getElementById('admin-total-slots');
    const availEl = document.getElementById('admin-available-slots');
    const occEl = document.getElementById('admin-occupied-slots');
    const resEl = document.getElementById('admin-reserved-slots');
    const pctEl = document.getElementById('admin-occupancy-percentage');

    const slots = CalibrationState.slots || [];
    const total = slots.length;
    const occupied = slots.filter(s => (s.status || '').toLowerCase() === 'occupied').length;
    const reserved = slots.filter(s => (s.status || '').toLowerCase() === 'reserved').length;
    const available = slots.filter(s => (s.status || '').toLowerCase() === 'available').length;

    const occPct = total > 0 ? ((occupied / total) * 100).toFixed(1) : '0.0';

    if (totalEl) totalEl.textContent = total;
    if (availEl) availEl.textContent = available;
    if (occEl) occEl.textContent = occupied;
    if (resEl) resEl.textContent = reserved;
    if (pctEl) pctEl.textContent = `${occPct}%`;
}

/**
 * Admin AI Detection Controls Handler
 */
function initAIDetectionControls() {
    const btnTriggerUpload = document.getElementById('btn-trigger-upload');
    const fileInput = document.getElementById('ai-image-input');
    const selectedFileName = document.getElementById('selected-file-name');
    const btnRunDetect = document.getElementById('btn-run-ai-detect');
    const btnRefreshStatus = document.getElementById('btn-refresh-status');
    const progressDiv = document.getElementById('ai-detection-progress');

    let currentSelectedFile = null;

    if (btnTriggerUpload && fileInput) {
        btnTriggerUpload.addEventListener('click', () => fileInput.click());
    }

    if (fileInput) {
        fileInput.addEventListener('change', () => {
            if (fileInput.files && fileInput.files.length > 0) {
                currentSelectedFile = fileInput.files[0];
                if (selectedFileName) selectedFileName.textContent = currentSelectedFile.name;
                if (btnRunDetect) btnRunDetect.disabled = false;
            }
        });
    }

    if (btnRunDetect) {
        btnRunDetect.addEventListener('click', async () => {
            if (!currentSelectedFile) {
                alert("Please select a parking image file first.");
                return;
            }

            if (progressDiv) progressDiv.style.display = 'block';
            btnRunDetect.disabled = true;
            btnRunDetect.innerHTML = '⏳ Running AI Detection...';

            const formData = new FormData();
            formData.append('file', currentSelectedFile);

            try {
                const res = await fetch('/api/v1/ai/detect', {
                    method: 'POST',
                    body: formData
                });

                if (!res.ok) {
                    const errData = await res.json().catch(() => ({}));
                    throw new Error(errData.detail || `Server error (HTTP ${res.status})`);
                }

                showStatusBadge("AI Detection completed & saved to backend!", "badge-green");
                await loadSlotsFromServer();

            } catch (err) {
                console.error("AI Detection Error:", err);
                showStatusBadge(`AI Detection Failed: ${err.message}`, "badge-red");
                alert(`AI Detection Failed: ${err.message}`);
            } finally {
                if (progressDiv) progressDiv.style.display = 'none';
                btnRunDetect.disabled = false;
                btnRunDetect.innerHTML = '🤖 Run AI';
            }
        });
    }
}
