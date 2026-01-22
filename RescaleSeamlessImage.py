import logging
import math
from pathlib import Path
from typing import Iterable, Optional


POW2_SIZES = (128, 256, 512, 1024, 2048, 4096)
SUPPORTED_EXTENSIONS = {".png", ".jpg"}


def _select_target_side(max_dim: int, pow2_sizes: Iterable[int]) -> Optional[int]:
    for size in pow2_sizes:
        if size >= max_dim:
            return size
    return None


def validate_image_path(source_path: Path, supported_extensions: Iterable[str] = SUPPORTED_EXTENSIONS) -> None:
    if not source_path.is_absolute():
        raise ValueError(f"Path is not absolute: {source_path}")

    if not source_path.exists() or not source_path.is_file():
        raise FileNotFoundError(f"File not found: {source_path}")

    if source_path.suffix.lower() not in supported_extensions:
        raise ValueError(
            f"Unsupported file extension: {source_path.suffix} (expected .png or .jpg)"
        )


def build_upscaled_output_path(source_path: Path) -> Path:
    return source_path.with_name(f"{source_path.stem}_upscaled{source_path.suffix}")


def rescale_image_to_pow2(
    source_path: Path,
    output_path: Path,
    pow2_sizes: Iterable[int] = POW2_SIZES,
    copy_if_no_upscale: bool = False,
) -> bool:
    validate_image_path(source_path)

    if not output_path.is_absolute():
        raise ValueError(f"Output path is not absolute: {output_path}")

    if output_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported output extension: {output_path.suffix} (expected .png or .jpg)"
        )

    if not output_path.parent.exists():
        raise FileNotFoundError(f"Output directory not found: {output_path.parent}")

    try:
        from PIL import Image
    except Exception as exc:
        raise RuntimeError(f"Failed to import Pillow: {exc}") from exc

    pow2_sizes_tuple = tuple(pow2_sizes)
    with Image.open(source_path) as src_image:
        width, height = src_image.size
        max_dim = max(width, height)
        target_side = _select_target_side(max_dim, pow2_sizes_tuple)

        if target_side is None:
            raise ValueError(
                f"Image size {width}x{height} exceeds max supported target ({pow2_sizes_tuple[-1]})."
            )

        scale_factor = target_side / float(max_dim)
        if scale_factor <= 1.0:
            if copy_if_no_upscale and output_path != source_path:
                src_image.save(output_path)
                return True
            return False

        new_width = int(math.ceil(width * scale_factor))
        new_height = int(math.ceil(height * scale_factor))

        resample = (
            Image.Resampling.LANCZOS
            if hasattr(Image, "Resampling")
            else Image.LANCZOS
        )
        result_image = src_image.resize((new_width, new_height), resample=resample)
        result_image.save(output_path)
        return True


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    try:
        raw_path = input("Enter absolute path to .png or .jpg file: ").strip().strip('"')
    except EOFError:
        logging.error("No input provided. Upscale aborted.")
        return 1

    if not raw_path:
        logging.error("Empty path provided. Upscale aborted.")
        return 1

    source_path = Path(raw_path)
    try:
        validate_image_path(source_path)
    except Exception as exc:
        logging.error(str(exc))
        return 1

    output_path = build_upscaled_output_path(source_path)

    logging.info("Source file: %s", source_path)
    logging.info("Output file: %s", output_path)
    if output_path.exists():
        logging.warning("Output file already exists and will be overwritten.")

    try:
        did_write = rescale_image_to_pow2(
            source_path,
            output_path,
            pow2_sizes=POW2_SIZES,
            copy_if_no_upscale=False,
        )
    except Exception as exc:
        logging.error("Upscale failed: %s", exc)
        return 1

    if not did_write:
        logging.info(
            "No upscale needed. Max side already at or above target for %s.",
            source_path,
        )
        return 0

    logging.info("Upscale succeeded. Saved: %s", output_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
