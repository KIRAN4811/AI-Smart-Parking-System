"""
Interactive OpenCV Parking Slot Calibration GUI Annotator Tool.
"""

import cv2
import numpy as np
import logging
from pathlib import Path
from typing import List, Optional

from .config import (
    DEFAULT_MAP_PATH,
    DEFAULT_OUTPUT_IMAGE_PATH,
    WINDOW_TITLE,
    MAGNIFIER_WINDOW_TITLE,
    KEY_UNDO,
    KEY_RESET,
    KEY_SKIP,
    KEY_SAVE,
    KEY_ZOOM_IN,
    KEY_ZOOM_OUT,
)
from .schema import ParkingSlot, SlotCoordinatesData
from .geometry import compute_slot_metadata
from .validator import SlotValidator, ValidationResult
from .storage import CalibrationStorage
from .visualizer import SlotVisualizer

logger = logging.getLogger(__name__)


class ParkingSlotAnnotator:
    """
    Interactive OpenCV calibration tool for marking parking slots.
    Allows user to click 4 corner points per slot, validates polygons,
    displays zoomed sub-pixel preview, and manages resume progress.
    """

    def __init__(
        self,
        image_path: Optional[Path] = None,
        json_path: Optional[Path] = None,
        auto_resume: bool = True,
    ):
        self.image_path = Path(image_path) if image_path else DEFAULT_MAP_PATH
        self.storage = CalibrationStorage(json_path=json_path)
        self.validator = SlotValidator()
        self.visualizer = SlotVisualizer()

        # Load reference map image
        if not self.image_path.exists():
            raise FileNotFoundError(f"Parking map image not found at {self.image_path}")

        self.raw_image = cv2.imread(str(self.image_path))
        if self.raw_image is None:
            raise ValueError(f"Failed to load image at {self.image_path}")

        self.img_height, self.img_width = self.raw_image.shape[:2]

        # Load state
        self.data: SlotCoordinatesData = (
            self.storage.load() if auto_resume else SlotCoordinatesData()
        )
        self.current_points: List[List[int]] = []
        self.current_slot_id: int = self._determine_next_slot_id()
        self.warning_msg: Optional[str] = None

        # Interactive Mouse / Zoom State
        self.cursor_x: int = 0
        self.cursor_y: int = 0
        self.zoom_level: float = 1.0
        self.window_name: str = WINDOW_TITLE
        self.magnifier_name: str = MAGNIFIER_WINDOW_TITLE

    def _determine_next_slot_id(self) -> int:
        """Find the next unassigned slot ID."""
        if not self.data.slots:
            return 1
        existing_ids = {s.slot_id for s in self.data.slots}
        next_id = 1
        while next_id in existing_ids:
            next_id += 1
        return next_id

    def mouse_callback(self, event: int, x: int, y: int, flags: int, param: any) -> None:
        """OpenCV Mouse Event Handler."""
        # Convert window display coordinates to original image coordinates
        real_x = int(round(x / self.zoom_level))
        real_y = int(round(y / self.zoom_level))

        self.cursor_x = max(0, min(self.img_width - 1, real_x))
        self.cursor_y = max(0, min(self.img_height - 1, real_y))

        # Left Click: Add Point
        if event == cv2.EVENT_LBUTTONDOWN:
            if len(self.current_points) < 4:
                self.current_points.append([self.cursor_x, self.cursor_y])
                self.warning_msg = None

                # When 4 points are placed, attempt validation and commit
                if len(self.current_points) == 4:
                    self._process_completed_slot()

        # Right Click: Undo Last Point
        elif event == cv2.EVENT_RBUTTONDOWN:
            self.undo_point()

    def _process_completed_slot(self) -> None:
        """Validate and commit current 4 points as a new slot."""
        val_res: ValidationResult = self.validator.validate(self.current_points)

        if val_res.is_valid:
            slot = compute_slot_metadata(self.current_slot_id, self.current_points)
            self.data = self.storage.add_or_update_slot(slot)
            logger.info(f"Calibrated Slot #{self.current_slot_id} successfully.")

            # Reset active points & increment slot ID
            self.current_points = []
            self.current_slot_id = self._determine_next_slot_id()
            self.warning_msg = None
        else:
            err_str = "; ".join(val_res.errors)
            self.warning_msg = f"Invalid Slot: {err_str}"
            logger.warning(f"Slot #{self.current_slot_id} validation failed: {err_str}")

    def undo_point(self) -> None:
        """Remove the last clicked corner point."""
        if self.current_points:
            self.current_points.pop()
            self.warning_msg = None

    def reset_current_slot(self) -> None:
        """Clear all active points for current slot."""
        self.current_points = []
        self.warning_msg = None

    def skip_slot(self) -> None:
        """Skip current slot ID and advance to next."""
        self.current_points = []
        self.current_slot_id += 1
        self.warning_msg = None

    def render_canvas(self) -> np.ndarray:
        """Synthesize current canvas frame with overlays."""
        canvas = self.raw_image.copy()

        # 1. Draw existing calibrated slots
        for slot in self.data.slots:
            self.visualizer.draw_slot(canvas, slot, thickness=2, show_label=True)

        # 2. Draw currently active corner points
        if self.current_points:
            self.visualizer.draw_active_points(
                canvas, self.current_points, self.current_slot_id
            )

        # 3. Draw status header banner
        self.visualizer.draw_status_bar(
            canvas,
            slot_id=self.current_slot_id,
            total_calibrated=len(self.data.slots),
            active_points_count=len(self.current_points),
            warning_msg=self.warning_msg,
            zoom_level=self.zoom_level,
        )

        return canvas

    def run(self) -> None:
        """Launch interactive OpenCV GUI loop."""
        cv2.namedWindow(self.window_name, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(self.window_name, 1100, 900)
        cv2.setMouseCallback(self.window_name, self.mouse_callback)

        logger.info("Launching Parking Slot Calibration GUI. Press 'q' to save & exit.")

        while True:
            canvas = self.render_canvas()

            # Apply canvas zoom scale if necessary
            if self.zoom_level != 1.0:
                h, w = canvas.shape[:2]
                disp_w = int(w * self.zoom_level)
                disp_h = int(h * self.zoom_level)
                disp_canvas = cv2.resize(canvas, (disp_w, disp_h), interpolation=cv2.INTER_LINEAR)
            else:
                disp_canvas = canvas

            cv2.imshow(self.window_name, disp_canvas)

            # Render sub-pixel magnifier lens window
            magnifier_img = self.visualizer.render_magnifier(
                canvas, self.cursor_x, self.cursor_y
            )
            if magnifier_img is not None:
                cv2.imshow(self.magnifier_name, magnifier_img)

            key = cv2.waitKey(20) & 0xFF

            if key in [ord(KEY_SAVE), 27]:  # 'q' or ESC
                logger.info("Saving progress and exiting calibration session.")
                self.storage.save(self.data)
                self.visualizer.export_overlay_image(
                    image_path=str(self.image_path),
                    data=self.data,
                    output_path=str(DEFAULT_OUTPUT_IMAGE_PATH),
                )
                break
            elif key == ord(KEY_UNDO):
                self.undo_point()
            elif key == ord(KEY_RESET):
                self.reset_current_slot()
            elif key == ord(KEY_SKIP):
                self.skip_slot()
            elif key == ord(KEY_ZOOM_IN):
                self.zoom_level = min(3.0, self.zoom_level + 0.2)
            elif key == ord(KEY_ZOOM_OUT):
                self.zoom_level = max(0.5, self.zoom_level - 0.2)

        cv2.destroyAllWindows()
