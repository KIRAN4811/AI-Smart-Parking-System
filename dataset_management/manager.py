"""
Hierarchy builder and dataset file manager.
"""

import shutil
import logging
from pathlib import Path
from typing import List, Optional
from .config import DatasetConfig
from .validator import ValidatedPair
from .splitter import SplitResult

logger = logging.getLogger(__name__)


class DatasetManager:
    """
    Creates target YOLO dataset folder hierarchy and copies files into split subdirectories.
    """

    def __init__(self, config: Optional[DatasetConfig] = None):
        self.config = config or DatasetConfig()

    def setup_directory_structure(self, target_dir: Optional[Path] = None) -> Path:
        """Create standard YOLO train, valid, test directory hierarchy."""
        tgt_dir = Path(target_dir) if target_dir else self.config.target_dataset_dir

        for split in ["train", "valid", "test"]:
            (tgt_dir / split / "images").mkdir(parents=True, exist_ok=True)
            (tgt_dir / split / "labels").mkdir(parents=True, exist_ok=True)

        logger.info(f"Initialized YOLO dataset folder hierarchy at '{tgt_dir}'")
        return tgt_dir

    def populate_dataset(
        self,
        split_result: SplitResult,
        target_dir: Optional[Path] = None,
        clear_existing: bool = True,
    ) -> bool:
        """
        Copy validated image and label files into split target directories.
        """
        tgt_dir = self.setup_directory_structure(target_dir)

        if clear_existing:
            self._clear_split_contents(tgt_dir)

        splits_map = [
            ("train", split_result.train_pairs),
            ("valid", split_result.valid_pairs),
            ("test", split_result.test_pairs),
        ]

        for split_name, pairs in splits_map:
            dest_img_dir = tgt_dir / split_name / "images"
            dest_lbl_dir = tgt_dir / split_name / "labels"

            for pair in pairs:
                try:
                    dest_img = dest_img_dir / pair.image_path.name
                    dest_lbl = dest_lbl_dir / pair.label_path.name

                    if self.config.copy_files:
                        shutil.copy2(pair.image_path, dest_img)
                        shutil.copy2(pair.label_path, dest_lbl)
                    else:
                        # Symlink if requested
                        dest_img.symlink_to(pair.image_path)
                        dest_lbl.symlink_to(pair.label_path)
                except Exception as ex:
                    logger.error(f"Failed to populate file '{pair.stem}' in {split_name}: {ex}")
                    return False

            logger.info(f"Populated {len(pairs)} samples into '{split_name}' split.")

        return True

    def _clear_split_contents(self, tgt_dir: Path) -> None:
        """Remove existing files in split directories before populating."""
        for split in ["train", "valid", "test"]:
            for sub in ["images", "labels"]:
                folder = tgt_dir / split / sub
                if folder.exists():
                    for f in folder.glob("*"):
                        if f.is_file():
                            try:
                                f.unlink(missing_ok=True)
                            except Exception as ex:
                                logger.debug(f"Could not remove existing file {f.name}: {ex}")
