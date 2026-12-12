"""
Official data.yaml configuration generator for Ultralytics YOLOv11.
"""

import logging
from pathlib import Path
from typing import Dict, Optional
from .config import DatasetConfig

logger = logging.getLogger(__name__)


class YAMLGenerator:
    """
    Generates official data.yaml file required for YOLOv11 model training.
    """

    def __init__(self, config: Optional[DatasetConfig] = None):
        self.config = config or DatasetConfig()

    def generate_data_yaml(
        self,
        target_dir: Optional[Path] = None,
        class_mapping: Optional[Dict[int, str]] = None,
    ) -> Path:
        """
        Generate and write data.yaml into target_dir.
        Returns path to created data.yaml file.
        """
        tgt_dir = Path(target_dir) if target_dir else self.config.target_dataset_dir
        classes = class_mapping if class_mapping is not None else self.config.class_mapping

        tgt_dir.mkdir(parents=True, exist_ok=True)
        yaml_path = tgt_dir / "data.yaml"

        lines = [
            f"# AI Smart Parking System - YOLOv11 Data Configuration",
            f"path: {tgt_dir.resolve().as_posix()}",
            f"train: train/images",
            f"val: valid/images",
            f"test: test/images",
            "",
            "names:",
        ]

        for cid in sorted(classes.keys()):
            cname = classes[cid]
            lines.append(f"  {cid}: {cname}")

        content = "\n".join(lines) + "\n"

        with open(yaml_path, "w", encoding="utf-8") as f:
            f.write(content)

        logger.info(f"Successfully generated official 'data.yaml' at '{yaml_path}'")
        return yaml_path
