"""
YOLO Label Generator Module for Synthetic Parking Dataset Generator
Converts pixel bounding boxes to standard normalized YOLO format (.txt) labels:
<class_id> <x_center> <y_center> <width> <height>
"""

import os
from typing import List, Tuple
from dataset_generator.config import YOLO_CLASS_ID, IMAGE_WIDTH, IMAGE_HEIGHT


def convert_pixel_bbox_to_yolo(
    bbox: Tuple[float, float, float, float],
    img_w: int = IMAGE_WIDTH,
    img_h: int = IMAGE_HEIGHT,
    class_id: int = YOLO_CLASS_ID
) -> str:
    """
    Converts pixel bounding box (xmin, ymin, xmax, ymax) to a normalized YOLO string:
    class_id x_center y_center width height
    All values normalized between 0.0 and 1.0.
    """
    xmin, ymin, xmax, ymax = bbox

    # Clamp coordinates to image dimensions
    xmin = max(0.0, min(float(img_w), xmin))
    ymin = max(0.0, min(float(img_h), ymin))
    xmax = max(0.0, min(float(img_w), xmax))
    ymax = max(0.0, min(float(img_h), ymax))

    box_w = xmax - xmin
    box_h = ymax - ymin
    
    x_center = xmin + (box_w / 2.0)
    y_center = ymin + (box_h / 2.0)

    # Normalize by image width and height
    norm_x_center = x_center / float(img_w)
    norm_y_center = y_center / float(img_h)
    norm_w = box_w / float(img_w)
    norm_h = box_h / float(img_h)

    return f"{class_id} {norm_x_center:.6f} {norm_y_center:.6f} {norm_w:.6f} {norm_h:.6f}"


def save_yolo_label_file(
    output_filepath: str,
    bboxes: List[Tuple[float, float, float, float]],
    img_w: int = IMAGE_WIDTH,
    img_h: int = IMAGE_HEIGHT,
    class_id: int = YOLO_CLASS_ID
):
    """
    Writes YOLO format text file containing all bounding box annotations for an image.
    """
    os.makedirs(os.path.dirname(output_filepath), exist_ok=True)

    lines = []
    for bbox in bboxes:
        yolo_str = convert_pixel_bbox_to_yolo(bbox, img_w=img_w, img_h=img_h, class_id=class_id)
        lines.append(yolo_str)

    with open(output_filepath, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + ("\n" if lines else ""))
