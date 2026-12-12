/**
 * Driver Parking Map Client Controller (Version 1 UI Rules)
 */

document.addEventListener('DOMContentLoaded', async () => {
    const gridContainer = document.getElementById('parking-grid');
    if (!gridContainer) return;

    try {
        const slots = await apiFetch('/parking/status?area_id=1');
        renderSlots(slots);
    } catch (err) {
        gridContainer.innerHTML = '<p class="placeholder-text text-red">Failed to load live parking map.</p>';
    }
});

function renderSlots(slots) {
    const gridContainer = document.getElementById('parking-grid');
    let availCount = 0, occCount = 0;

    gridContainer.innerHTML = '';
    slots.forEach(slot => {
        // Version 1 maps internal statuses to either AVAILABLE or OCCUPIED
        const displayStatus = (slot.status === 'OCCUPIED') ? 'OCCUPIED' : 'AVAILABLE';
        const statusClass = displayStatus.toLowerCase();

        if (displayStatus === 'AVAILABLE') availCount++;
        else occCount++;

        const card = document.createElement('div');
        card.className = `slot-card ${statusClass}`;
        card.innerHTML = `
            <strong>${slot.slot_number}</strong>
            <div style="font-size: 0.8rem; margin-top: 0.4rem;">${displayStatus}</div>
        `;
        gridContainer.appendChild(card);
    });

    const availEl = document.getElementById('count-available');
    const occEl = document.getElementById('count-occupied');

    if (availEl) availEl.innerText = availCount;
    if (occEl) occEl.innerText = occCount;
}
