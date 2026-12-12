"""
Deterministic train/val/test dataset splitter.
"""

import random
import logging
from typing import List, Optional
from dataclasses import dataclass, field
from .config import DatasetConfig
from .validator import ValidatedPair

logger = logging.getLogger(__name__)


@dataclass
class SplitResult:
    train_pairs: List[ValidatedPair] = field(default_factory=list)
    valid_pairs: List[ValidatedPair] = field(default_factory=list)
    test_pairs: List[ValidatedPair] = field(default_factory=list)


class DatasetSplitter:
    """
    Splits validated image/label pairs into train (70%), validation (20%), and test (10%) sets.
    Supports random seed for 100% reproducible splits with zero data leakage.
    """

    def __init__(self, config: Optional[DatasetConfig] = None):
        self.config = config or DatasetConfig()

    def split_dataset(
        self,
        pairs: List[ValidatedPair],
        train_ratio: Optional[float] = None,
        valid_ratio: Optional[float] = None,
        test_ratio: Optional[float] = None,
        random_seed: Optional[int] = None,
    ) -> SplitResult:
        """
        Partition list of pairs into train, val, test splits cleanly.
        """
        if not pairs:
            return SplitResult()

        tr_r = train_ratio if train_ratio is not None else self.config.train_ratio
        val_r = valid_ratio if valid_ratio is not None else self.config.valid_ratio
        tst_r = test_ratio if test_ratio is not None else self.config.test_ratio
        seed = random_seed if random_seed is not None else self.config.random_seed

        # Normalize ratios
        total_r = tr_r + val_r + tst_r
        if total_r <= 0:
            tr_r, val_r, tst_r = 0.70, 0.20, 0.10
        else:
            tr_r /= total_r
            val_r /= total_r
            tst_r /= total_r

        # Create reproducible shuffled copy
        shuffled_pairs = list(pairs)
        rng = random.Random(seed)
        rng.shuffle(shuffled_pairs)

        n_total = len(shuffled_pairs)
        n_train = int(round(n_total * tr_r))
        n_valid = int(round(n_total * val_r))

        # Ensure every non-empty dataset gets at least 1 train sample if possible
        if n_total > 0 and n_train == 0:
            n_train = 1

        train_pairs = shuffled_pairs[:n_train]
        valid_pairs = shuffled_pairs[n_train : n_train + n_valid]
        test_pairs = shuffled_pairs[n_train + n_valid :]

        logger.info(
            f"Dataset Split Completed (Seed={seed}): "
            f"Total={n_total} -> Train={len(train_pairs)}, Valid={len(valid_pairs)}, Test={len(test_pairs)}"
        )

        return SplitResult(
            train_pairs=train_pairs,
            valid_pairs=valid_pairs,
            test_pairs=test_pairs,
        )
