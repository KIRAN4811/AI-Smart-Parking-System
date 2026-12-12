# CRUD Package Initialization
from backend.app.crud.parking_slot import (
    get_all_parking_slots,
    get_parking_slot_by_number,
    update_parking_slot_status,
    get_parking_summary,
    seed_parking_slots_bulk
)
from backend.app.crud.crud_reservation import (
    create_reservation,
    get_reservation,
    get_all_reservations,
    cancel_reservation,
    delete_reservation,
    generate_unique_reservation_id
)
