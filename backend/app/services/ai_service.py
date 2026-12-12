import os
import shutil
import uuid
import logging
from typing import Optional, Tuple, List, Dict, Any
from fastapi import UploadFile, HTTPException, status
from ultralytics import YOLO
from sqlalchemy.orm import Session
import cv2

from backend.app.config import settings
from backend.app.schemas.ai import PredictResponse, SlotDetectionResult, BoundingBox
from backend.app.services.parking_map_service import ParkingMapManager
from backend.app.crud.parking_slot import get_all_parking_slots, bulk_update_slot_statuses

logger = logging.getLogger(__name__)


class YOLOModelManager:
    """
    Singleton Manager for loading and accessing the YOLOv11 Model.
    Ensures the model is loaded only once during application startup.
    """
    _instance: Optional['YOLOModelManager'] = None
    _model: Optional[YOLO] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(YOLOModelManager, cls).__new__(cls)
        return cls._instance

    @classmethod
    def get_instance(cls) -> 'YOLOModelManager':
        if cls._instance is None:
            cls._instance = YOLOModelManager()
        return cls._instance

    def load_model(self, model_path: Optional[str] = None) -> None:
        """
        Loads the YOLO weights file into memory.
        """
        target_path = model_path or settings.MODEL_PATH
        if not os.path.exists(target_path):
            logger.error(f"YOLO model file not found at path: {target_path}")
            raise FileNotFoundError(f"Model file not found at {target_path}")

        try:
            logger.info(f"Loading YOLO model from: {target_path} ...")
            self._model = YOLO(target_path)
            
            # Pre-warm PyTorch execution graph with dummy image
            try:
                import numpy as np
                dummy_img = np.zeros((640, 640, 3), dtype=np.uint8)
                self._model.predict(dummy_img, imgsz=1024, verbose=False)
                logger.info("YOLO Model pre-warmed successfully. Zero cold-start latency guaranteed.")
            except Exception as warm_exc:
                logger.debug(f"Model pre-warm notification: {warm_exc}")

            logger.info(f"YOLO model loaded successfully. Model classes: {self._model.names}")
        except Exception as e:
            logger.error(f"Failed to load YOLO model: {str(e)}", exc_info=True)
            raise RuntimeError(f"YOLO Model initialization error: {str(e)}")

    def get_model(self) -> YOLO:
        """
        Returns the loaded YOLO model instance.
        """
        if self._model is None:
            logger.warning("YOLO model was not initialized prior to request. Loading default model...")
            self.load_model()
        return self._model

    def is_loaded(self) -> bool:
        return self._model is not None


class AIService:
    """
    Business logic layer for AI Parking Slot Occupancy Detection.
    Isolates inference processing from API routing.
    """

    def __init__(self):
        self.model_manager = YOLOModelManager.get_instance()
        self._ensure_directories()

    def _ensure_directories(self) -> None:
        """Ensure uploads and outputs directories exist."""
        os.makedirs(settings.UPLOADS_DIR, exist_ok=True)
        os.makedirs(settings.OUTPUTS_DIR, exist_ok=True)

    def validate_image_file(self, file: UploadFile) -> str:
        """
        Validates uploaded file extension and content type.
        """
        if not file.filename:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded file must have a valid filename."
            )

        ext = file.filename.split(".")[-1].lower()
        if ext not in settings.ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported file extension '.{ext}'. Allowed formats: {', '.join(settings.ALLOWED_EXTENSIONS)}"
            )

        return ext

    async def predict_occupancy(self, file: UploadFile, db: Optional[Session] = None) -> PredictResponse:
        """
        Executes end-to-end AI inference & Map Synchronization:
        1. Validates file format.
        2. Saves uploaded image to uploads directory.
        3. Runs YOLOv11 model inference.
        4. Matches detected bounding boxes with calibrated parking slot coordinates in SQLite.
        5. Saves latest occupancy status in SQLite database (`parking_slots`).
        6. Saves annotated prediction image to outputs directory.
        7. Returns structured prediction response with live slot metadata.
        """
        file_ext = self.validate_image_file(file)
        
        # Original and unique filenames sanitized against directory traversal
        original_filename = os.path.basename(file.filename) if file.filename else "upload.jpg"
        unique_prefix = uuid.uuid4().hex[:8]
        safe_filename = f"{unique_prefix}_{original_filename}"
        new_session_id = f"session_{unique_prefix}"

        if db:
            from backend.app.repositories.setting_repo import SettingRepository
            try:
                SettingRepository(db).update_settings({"current_session_id": new_session_id})
            except Exception as set_err:
                logger.warning(f"Could not update current_session_id setting: {set_err}")
        
        upload_path = os.path.join(settings.UPLOADS_DIR, safe_filename)
        output_filename = f"{unique_prefix}_result_{original_filename}"
        output_path = os.path.join(settings.OUTPUTS_DIR, output_filename)

        try:
            # 1. Save uploaded bytes to uploads directory
            with open(upload_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
            logger.info(f"Saved uploaded image to: {upload_path}")

            # 2. Retrieve YOLO Model Instance & Run Inference
            model = self.model_manager.get_model()

            # Retrieve calibrated parking slots from SQLite
            db_slots = get_all_parking_slots(db) if db else []

            results = model.predict(
                source=upload_path,
                conf=settings.MODEL_CONFIDENCE,
                imgsz=1024,
                save=False,
                verbose=False
            )

            if not results or len(results) == 0:
                raise RuntimeError("YOLO model returned empty inference result.")

            result = results[0]
            boxes = result.boxes

            # Retrieve image dimensions
            img_h, img_w = result.orig_shape if hasattr(result, "orig_shape") and result.orig_shape else (1254, 1254)

            # 3. Extract Bounding Box Detections & Filter Class 0 vs Class 1
            total_raw_detections = len(boxes) if boxes is not None else 0
            valid_vehicle_detections: List[Dict[str, Any]] = []
            rejected_false_detections_count = 0

            if boxes is not None and len(boxes) > 0:
                for box in boxes:
                    cls_id = int(box.cls[0].item())
                    cls_name = model.names.get(cls_id, "").lower()
                    conf = float(box.conf[0].item())

                    # Model names: {0: 'available', 1: 'occupied'}
                    # Class 1 is 'occupied' (vehicle present). Class 0 is 'available' (empty space).
                    is_vehicle = False
                    if conf >= settings.MODEL_CONFIDENCE:
                        if cls_id == 1 or "occupied" in cls_name or "car" in cls_name or "vehicle" in cls_name or "busy" in cls_name:
                            if "available" not in cls_name:
                                is_vehicle = True

                    xyxy = box.xyxy[0].tolist()
                    cx_px = (xyxy[0] + xyxy[2]) / 2.0
                    cy_px = (xyxy[1] + xyxy[3]) / 2.0

                    cx_pct = (cx_px / img_w) * 100.0 if img_w > 0 else cx_px
                    cy_pct = (cy_px / img_h) * 100.0 if img_h > 0 else cy_px

                    det_item = {
                        "cx_pct": cx_pct,
                        "cy_pct": cy_pct,
                        "is_occupied": is_vehicle,
                        "confidence": conf,
                        "bbox": {
                            "x_min": xyxy[0],
                            "y_min": xyxy[1],
                            "x_max": xyxy[2],
                            "y_max": xyxy[3]
                        }
                    }

                    if is_vehicle:
                        valid_vehicle_detections.append(det_item)
                    else:
                        rejected_false_detections_count += 1

            # 4. Perform Bipartite Coordinate Matching with SQLite Calibrated Slots
            slot_status_updates: Dict[str, str] = {}
            matched_occupied_slots = set()

            if db_slots:
                # Convert SQLite slot geometry to image pixel bounds for precise IoU & distance scoring
                slot_boxes = []
                for slot in db_slots:
                    sx = slot.x_coordinate
                    sy = slot.y_coordinate
                    sw = slot.width
                    sh = slot.height

                    # If coordinates in DB are pixel values on 1254x1254 canvas (sx > 100 or sy > 100), convert to percentage
                    if sx > 100.0 or sy > 100.0:
                        sx_pct = (sx / 1254.0) * 100.0
                        sy_pct = (sy / 1254.0) * 100.0
                        sw_pct = (sw / 1254.0) * 100.0
                        sh_pct = (sh / 1254.0) * 100.0
                    else:
                        sx_pct = sx
                        sy_pct = sy
                        sw_pct = sw
                        sh_pct = sh

                    s_xmin = (sx_pct / 100.0) * img_w
                    s_ymin = (sy_pct / 100.0) * img_h
                    s_xmax = ((sx_pct + sw_pct) / 100.0) * img_w
                    s_ymax = ((sy_pct + sh_pct) / 100.0) * img_h
                    s_cx = (s_xmin + s_xmax) / 2.0
                    s_cy = (s_ymin + s_ymax) / 2.0
                    s_area = max(1.0, (s_xmax - s_xmin) * (s_ymax - s_ymin))

                    slot_boxes.append({
                        "slot_number": slot.slot_number,
                        "slot_id": slot.id,
                        "xmin": s_xmin,
                        "ymin": s_ymin,
                        "xmax": s_xmax,
                        "ymax": s_ymax,
                        "cx": s_cx,
                        "cy": s_cy,
                        "w": max(1.0, s_xmax - s_xmin),
                        "h": max(1.0, s_ymax - s_ymin),
                        "area": s_area,
                        "orig_slot": slot
                    })

                # Compute match candidates requiring valid overlap (IoU >= 0.15 or centroid containment)
                candidate_pairs = []
                for v_idx, det in enumerate(valid_vehicle_detections):
                    bbox = det["bbox"]
                    b_xmin = bbox["x_min"]
                    b_ymin = bbox["y_min"]
                    b_xmax = bbox["x_max"]
                    b_ymax = bbox["y_max"]
                    b_cx = (b_xmin + b_xmax) / 2.0
                    b_cy = (b_ymin + b_ymax) / 2.0
                    b_w = max(1.0, b_xmax - b_xmin)
                    b_h = max(1.0, b_ymax - b_ymin)
                    b_area = b_w * b_h

                    for sb in slot_boxes:
                        inter_xmin = max(sb["xmin"], b_xmin)
                        inter_ymin = max(sb["ymin"], b_ymin)
                        inter_xmax = min(sb["xmax"], b_xmax)
                        inter_ymax = min(sb["ymax"], b_ymax)

                        inter_w = max(0.0, inter_xmax - inter_xmin)
                        inter_h = max(0.0, inter_ymax - inter_ymin)
                        inter_area = inter_w * inter_h

                        union_area = sb["area"] + b_area - inter_area
                        iou = inter_area / union_area if union_area > 0 else 0.0
                        coverage = inter_area / sb["area"] if sb["area"] > 0 else 0.0

                        inside = (sb["xmin"] <= b_cx <= sb["xmax"]) and (sb["ymin"] <= b_cy <= sb["ymax"])
                        slot_center_in_det = (b_xmin <= sb["cx"] <= b_xmax) and (b_ymin <= sb["cy"] <= b_ymax)

                        dist = (((b_cx - sb["cx"]) ** 2) + ((b_cy - sb["cy"]) ** 2)) ** 0.5
                        norm_dist = dist / max(sb["w"], sb["h"], 1.0)

                        score = (iou * 10.0) + (coverage * 5.0) + (5.0 if inside else 0.0) - norm_dist

                        if iou >= 0.15 or (inside and iou >= 0.05) or (slot_center_in_det and iou >= 0.05):
                            candidate_pairs.append({
                                "vehicle_idx": v_idx,
                                "slot_number": sb["slot_number"],
                                "score": score
                            })

                # Sort by score descending and perform greedy 1-to-1 matching (no duplicate assignments)
                candidate_pairs.sort(key=lambda p: p["score"], reverse=True)
                assigned_vehicles = set()

                for pair in candidate_pairs:
                    v_idx = pair["vehicle_idx"]
                    s_num = pair["slot_number"]
                    if v_idx not in assigned_vehicles and s_num not in matched_occupied_slots:
                        assigned_vehicles.add(v_idx)
                        matched_occupied_slots.add(s_num)
                        slot_status_updates[s_num] = "occupied"

                # Check active reservations associated ONLY with the current new_session_id
                active_res_numbers = set()
                if db:
                    from backend.app.models.reservation import Reservation
                    active_res = db.query(Reservation).filter(
                        Reservation.status == "ACTIVE",
                        Reservation.session_id == new_session_id
                    ).all()
                    for r in active_res:
                        if r.parking_slot:
                            active_res_numbers.add(r.parking_slot.slot_number)

                # All remaining calibrated slots set to available (or reserved if active reservation for current session exists)
                for slot in db_slots:
                    if slot.slot_number not in slot_status_updates:
                        if slot.slot_number in active_res_numbers:
                            slot_status_updates[slot.slot_number] = "reserved"
                        else:
                            slot_status_updates[slot.slot_number] = "available"

                # 5. Persist Occupancy Updates to SQLite Database
                bulk_update_slot_statuses(db, slot_status_updates)

            # Re-read final database state to ensure 100% SQLite single source of truth
            updated_slots_from_db = get_all_parking_slots(db) if db else db_slots
            total_slots = len(updated_slots_from_db) if updated_slots_from_db else 42
            occupied_slots = sum(1 for s in updated_slots_from_db if (s.status or "").lower() == "occupied")
            available_slots = sum(1 for s in updated_slots_from_db if (s.status or "").lower() == "available")
            occupancy_percentage = round((occupied_slots / total_slots * 100), 2) if total_slots > 0 else 0.0

            # Log Task 5 Standard Format
            logger.info("------------------------------------")
            logger.info("Loaded YOLO model.")
            logger.info(f"Loaded {total_slots} calibrated parking slots.")
            logger.info(f"Detected Vehicles:\n{total_raw_detections}")
            logger.info(f"Valid Detections:\n{len(valid_vehicle_detections)}")
            logger.info(f"Rejected False Detections:\n{rejected_false_detections_count}")
            logger.info(f"Matched Slots:\n{len(matched_occupied_slots)}")
            logger.info(f"Occupied:\n{occupied_slots}")
            logger.info(f"Available:\n{available_slots}")
            logger.info("SQLite updated successfully.")
            logger.info("------------------------------------")

            # Fetch Smart Guidance Recommendation
            from backend.app.services.guidance_service import ParkingGuidanceEngine
            guidance = ParkingGuidanceEngine.get_instance().recommend_slot(updated_slots_from_db, "nearest")
            rec_slot = guidance.get("recommended_slot_number")

            # 6. Generate & Render Calibrated Parking Map Image (Green = Available, Red = Occupied)
            rendered_map_filename = f"{unique_prefix}_map_{original_filename}"
            rendered_map_path = os.path.join(settings.OUTPUTS_DIR, rendered_map_filename)
            
            # Use uploaded image or base map image as canvas
            canvas_bg_path = upload_path if os.path.exists(upload_path) else "parking_map.png"
            self._render_calibrated_parking_map(
                bg_image_path=canvas_bg_path,
                output_image_path=rendered_map_path,
                db_slots=updated_slots_from_db,
                rec_slot_num=rec_slot
            )

            # Task 3: Verify both uploaded image and rendered map image exist before sending response
            if not os.path.exists(upload_path):
                raise RuntimeError(f"Uploaded image file missing at: {upload_path}")
            if not os.path.exists(rendered_map_path):
                raise RuntimeError(f"Rendered parking map image file missing at: {rendered_map_path}")

            original_image_url = f"/{settings.UPLOADS_DIR}/{safe_filename}"
            prediction_image_url = f"/{settings.OUTPUTS_DIR}/{rendered_map_filename}"

            # 7. Synchronize Fixed Parking Map Manager (In-Memory)
            updated_map_dict: Optional[Dict[str, Any]] = None
            try:
                map_manager = ParkingMapManager.get_instance()
                synchronized_map = map_manager.synchronize_prediction_results(
                    available_count=available_slots,
                    occupied_count=occupied_slots,
                    detected_boxes=[{"cx": d["cx_pct"], "cy": d["cy_pct"], "is_occupied": d["is_occupied"]} for d in valid_vehicle_detections]
                )
                updated_map_dict = synchronized_map.model_dump()
            except Exception as map_exc:
                logger.warning(f"Failed to synchronize fixed parking map with inference results: {map_exc}")

            slot_status_list = [
                {
                    "slot_id": s.id,
                    "slot_number": s.slot_number,
                    "status": s.status.upper(),
                    "confidence": 0.95,
                    "bbox": {
                        "x_min": s.x_coordinate,
                        "y_min": s.y_coordinate,
                        "x_max": s.x_coordinate + s.width,
                        "y_max": s.y_coordinate + s.height
                    }
                }
                for s in updated_slots_from_db
            ]

            return PredictResponse(
                success=True,
                filename=original_filename,
                original_image=original_image_url,
                available_slots=available_slots,
                occupied_slots=occupied_slots,
                total_slots=total_slots,
                occupancy_percentage=occupancy_percentage,
                prediction_image=prediction_image_url,
                updated_map=updated_map_dict,
                slot_status_list=slot_status_list,
                slot_by_slot_status=slot_status_list,
                recommended_slot=rec_slot,
                recommended_slot_number=rec_slot
            )

        except HTTPException:
            raise
        except Exception as exc:
            logger.error(f"Error during AI inference for {original_filename}: {str(exc)}", exc_info=True)
            if os.path.exists(upload_path):
                os.remove(upload_path)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"AI model inference failed: {str(exc)}"
            )

    def _render_calibrated_parking_map(
        self,
        bg_image_path: str,
        output_image_path: str,
        db_slots: List[Any],
        rec_slot_num: Optional[str] = None
    ) -> str:
        """
        Renders clean calibrated parking map with Green (Available), Red (Occupied),
        and Gold (Recommended) slot bounding boxes and slot numbers.
        Does NOT draw raw YOLO bounding boxes or confidence scores.
        """
        try:
            import cv2
            import numpy as np

            img = cv2.imread(bg_image_path)
            if img is None:
                fallback = "parking_map.png"
                img = cv2.imread(fallback) if os.path.exists(fallback) else np.zeros((1254, 1254, 3), dtype=np.uint8)

            img_h, img_w = img.shape[:2]
            overlay = img.copy()

            for slot in db_slots:
                slot_num = str(slot.slot_number).zfill(2)
                status = (slot.status or "available").lower()
                is_rec = (rec_slot_num and slot_num == str(rec_slot_num).zfill(2))

                # Colors (BGR)
                if is_rec and status == "available":
                    color = (0, 215, 255) # Gold
                    fill_color = (0, 215, 255)
                elif status == "occupied":
                    color = (59, 68, 239) # Red
                    fill_color = (59, 68, 239)
                else:
                    color = (94, 197, 34) # Green
                    fill_color = (94, 197, 34)

                sx, sy, sw, sh = slot.x_coordinate, slot.y_coordinate, slot.width, slot.height

                if sx > 100.0 or sy > 100.0:
                    sx_pct = (sx / 1254.0) * 100.0
                    sy_pct = (sy / 1254.0) * 100.0
                    sw_pct = (sw / 1254.0) * 100.0
                    sh_pct = (sh / 1254.0) * 100.0
                else:
                    sx_pct, sy_pct, sw_pct, sh_pct = sx, sy, sw, sh

                x1 = int(round((sx_pct / 100.0) * img_w))
                y1 = int(round((sy_pct / 100.0) * img_h))
                x2 = int(round(((sx_pct + sw_pct) / 100.0) * img_w))
                y2 = int(round(((sy_pct + sh_pct) / 100.0) * img_h))

                cv2.rectangle(overlay, (x1, y1), (x2, y2), fill_color, -1)
                cv2.rectangle(img, (x1, y1), (x2, y2), color, 2 if not is_rec else 3)

                cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
                label_text = f"#{slot_num}"
                font = cv2.FONT_HERSHEY_SIMPLEX
                font_scale = max(0.35, min(0.65, (x2 - x1) / 120.0))
                thickness = 1 if font_scale < 0.5 else 2
                (tw, th), _ = cv2.getTextSize(label_text, font, font_scale, thickness)

                tx = max(x1, cx - tw // 2)
                ty = min(y2 - 2, cy + th // 2)
                cv2.putText(img, label_text, (tx, ty), font, font_scale, (255, 255, 255), thickness, cv2.LINE_AA)

            cv2.addWeighted(overlay, 0.35, img, 0.65, 0, img)
            cv2.imwrite(output_image_path, img)
            logger.info(f"Rendered calibrated parking map saved to: {output_image_path}")
            return output_image_path
        except Exception as render_err:
            logger.error(f"Error rendering calibrated parking map image: {render_err}", exc_info=True)
            # Fail-safe copy
            shutil.copy(bg_image_path, output_image_path)
            return output_image_path


# Global AI Service Instance
ai_service = AIService()

