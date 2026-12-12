"""
Visualizer module for rendering parking slot overlays and static calibrated images.
"""

import cv2
import numpy as np
from typing import List, Tuple, Optional
from .schema import ParkingSlot, SlotCoordinatesData
from .config import (
    COLOR_VALID_LINE,
    COLOR_INVALID_LINE,
    COLOR_ACTIVE_LINE,
    COLOR_POINT_MARKER,
    COLOR_CENTER_LABEL,
    COLOR_MAGNIFIER_BORDER,
    COLOR_TEXT_BG,
    MAGNIFIER_SIZE,
    MAGNIFIER_ZOOM,
)


class SlotVisualizer:
    """
    Renders parking slot polygons, point markers, slot numbers, status text,
    and sub-pixel magnifier windows on OpenCV images.
    """

    @staticmethod
    def draw_slot(
        canvas: np.ndarray,
        slot: ParkingSlot,
        thickness: int = 2,
        show_label: bool = True,
        override_color: Optional[Tuple[int, int, int]] = None,
    ) -> np.ndarray:
        """Draw an individual completed parking slot polygon and its center slot ID."""
        color = override_color if override_color else (COLOR_VALID_LINE if slot.is_valid else COLOR_INVALID_LINE)

        pts = np.array(slot.points, dtype=np.int32).reshape((-1, 1, 2))
        cv2.polylines(canvas, [pts], isClosed=True, color=color, thickness=thickness)

        # Fill semi-transparent polygon overlay
        overlay = canvas.copy()
        cv2.fillPoly(overlay, [pts], color=color)
        cv2.addWeighted(overlay, 0.15, canvas, 0.85, 0, canvas)

        if show_label:
            cx, cy = int(round(slot.center[0])), int(round(slot.center[1]))
            text = str(slot.slot_id)
            font = cv2.FONT_HERSHEY_SIMPLEX
            font_scale = 0.6
            text_thickness = 2

            # Text background badge
            (tw, th), _ = cv2.getTextSize(text, font, font_scale, text_thickness)
            badge_pt1 = (cx - tw // 2 - 4, cy - th // 2 - 4)
            badge_pt2 = (cx + tw // 2 + 4, cy + th // 2 + 4)
            cv2.rectangle(canvas, badge_pt1, badge_pt2, (0, 0, 0), -1)
            cv2.rectangle(canvas, badge_pt1, badge_pt2, color, 1)

            cv2.putText(
                canvas,
                text,
                (cx - tw // 2, cy + th // 2),
                font,
                font_scale,
                COLOR_CENTER_LABEL,
                text_thickness,
                cv2.LINE_AA,
            )

        return canvas

    @staticmethod
    def draw_active_points(
        canvas: np.ndarray, points: List[List[int]], current_slot_id: int
    ) -> np.ndarray:
        """Draw points currently being clicked for an active slot."""
        for idx, pt in enumerate(points):
            cv2.circle(canvas, (pt[0], pt[1]), 5, COLOR_POINT_MARKER, -1)
            cv2.circle(canvas, (pt[0], pt[1]), 7, (255, 255, 255), 1)
            cv2.putText(
                canvas,
                f"P{idx+1}",
                (pt[0] + 8, pt[1] - 8),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.45,
                (255, 255, 255),
                1,
                cv2.LINE_AA,
            )

        if len(points) > 1:
            pts_arr = np.array(points, dtype=np.int32).reshape((-1, 1, 2))
            cv2.polylines(canvas, [pts_arr], isClosed=False, color=COLOR_ACTIVE_LINE, thickness=2)

        return canvas

    @staticmethod
    def draw_status_bar(
        canvas: np.ndarray,
        slot_id: int,
        total_calibrated: int,
        active_points_count: int,
        warning_msg: Optional[str] = None,
        zoom_level: float = 1.0,
    ) -> np.ndarray:
        """Draw top banner status bar with hotkey guides and warnings."""
        h, w = canvas.shape[:2]
        banner_height = 65

        # Background banner
        cv2.rectangle(canvas, (0, 0), (w, banner_height), COLOR_TEXT_BG, -1)
        cv2.line(canvas, (0, banner_height), (w, banner_height), (100, 100, 100), 1)

        # Left Column: Status info
        line1 = f"Slot ID: #{slot_id} | Total Calibrated: {total_calibrated} | Active Points: {active_points_count}/4 | Zoom: {zoom_level:.1f}x"
        line2 = "Click 4 corners (TL -> TR -> BR -> BL) | [U] Undo | [R] Reset | [S] Skip | [Q] Save & Exit"

        cv2.putText(canvas, line1, (15, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(canvas, line2, (15, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (200, 200, 200), 1, cv2.LINE_AA)

        # Right Column: Warning / Status badge
        if warning_msg:
            (tw, th), _ = cv2.getTextSize(warning_msg, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
            cv2.rectangle(canvas, (w - tw - 25, 10), (w - 10, 40), (0, 0, 180), -1)
            cv2.putText(
                canvas,
                warning_msg,
                (w - tw - 20, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.45,
                (255, 255, 255),
                1,
                cv2.LINE_AA,
            )

        return canvas

    @staticmethod
    def render_magnifier(
        image: np.ndarray, cursor_x: int, cursor_y: int
    ) -> Optional[np.ndarray]:
        """
        Crop a square region around cursor_x, cursor_y, zoom it in, and draw crosshairs.
        Returns a zoomed square image patch.
        """
        h, w = image.shape[:2]
        crop_size = int(MAGNIFIER_SIZE / MAGNIFIER_ZOOM)
        half_crop = crop_size // 2

        x1 = max(0, cursor_x - half_crop)
        y1 = max(0, cursor_y - half_crop)
        x2 = min(w, x1 + crop_size)
        y2 = min(h, y1 + crop_size)

        # Adjust crop box if near boundary
        x1 = max(0, x2 - crop_size)
        y1 = max(0, y2 - crop_size)

        patch = image[y1:y2, x1:x2].copy()
        if patch.size == 0:
            return None

        # Resize patch to MAGNIFIER_SIZE x MAGNIFIER_SIZE
        zoomed = cv2.resize(patch, (MAGNIFIER_SIZE, MAGNIFIER_SIZE), interpolation=cv2.INTER_NEAREST)

        # Draw center crosshair
        ch = MAGNIFIER_SIZE // 2
        cv2.line(zoomed, (ch - 10, ch), (ch + 10, ch), (0, 255, 0), 1)
        cv2.line(zoomed, (ch, ch - 10), (ch, ch + 10), (0, 255, 0), 1)
        cv2.circle(zoomed, (ch, ch), 2, (0, 0, 255), -1)

        # Outer border
        cv2.rectangle(
            zoomed, (0, 0), (MAGNIFIER_SIZE - 1, MAGNIFIER_SIZE - 1), COLOR_MAGNIFIER_BORDER, 2
        )

        return zoomed

    @classmethod
    def export_overlay_image(
        cls,
        image_path: str,
        data: SlotCoordinatesData,
        output_path: str,
    ) -> bool:
        """
        Draw all calibrated slots onto reference map and save as output image.
        """
        map_img = cv2.imread(image_path)
        if map_img is None:
            return False

        for slot in data.slots:
            cls.draw_slot(map_img, slot, thickness=2, show_label=True)

        # Summary badge at bottom left
        h, w = map_img.shape[:2]
        summary_text = f"Total Calibrated Slots: {len(data.slots)}"
        cv2.putText(
            map_img,
            summary_text,
            (20, h - 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2,
            cv2.LINE_AA,
        )

        cv2.imwrite(output_path, map_img)
        return True
